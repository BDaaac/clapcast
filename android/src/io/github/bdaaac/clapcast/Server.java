package io.github.bdaaac.clapcast;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.Build;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Log;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.math.BigInteger;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyPairGenerator;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.security.spec.ECGenParameterSpec;
import java.util.Calendar;
import java.util.Map;
import java.util.concurrent.Semaphore;
import java.util.concurrent.atomic.AtomicInteger;
import javax.net.ssl.KeyManagerFactory;
import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLServerSocket;
import javax.net.ssl.SSLSocket;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Answers the computer: "is there a phone here?" over UDP, pairing and the picture over TLS.
 * A message is a type byte, a 4-byte length and the data. J is JSON, F is a frame, A means "got it".
 */
final class Server {
    static final int PORT = 47811;
    private static final String TAG = "Clapcast", ALIAS = "clapcast", QUESTION = "CLAPCAST1?";
    private static final int GUESTS = 6, IN_FLIGHT = 2, TRIES = 5;

    interface Owner {
        /** Somebody connected or left, or a computer was added. */
        void changed();
    }

    private final Context context;
    private final Owner owner;
    private final SharedPreferences store;
    private final Semaphore guests = new Semaphore(GUESTS);
    private final byte[] certificate;
    private final SSLContext tls;
    private SSLServerSocket door;
    private DatagramSocket bell;
    private volatile boolean closed;
    private volatile SSLSocket watcher;     // the computer that is getting the picture
    volatile String watching;               // and its name
    private int wrong;                      // failed attempts with the current code
    volatile String code;                   // shown on the screen now, or null: no pairing

    Server(Context context, Owner owner) throws GeneralSecurityException, IOException {
        this.context = context;
        this.owner = owner;
        store = context.getSharedPreferences("computers", Context.MODE_PRIVATE);
        KeyStore keys = KeyStore.getInstance("AndroidKeyStore");
        keys.load(null);
        if (!keys.containsAlias(ALIAS)) {
            makeKey();
        }
        certificate = Pairing.sha(keys.getCertificate(ALIAS).getEncoded());
        KeyManagerFactory managers = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm());
        managers.init(keys, null);
        tls = SSLContext.getInstance("TLS");
        tls.init(managers.getKeyManagers(), null, null);
        door = (SSLServerSocket) tls.getServerSocketFactory().createServerSocket();
        door.setReuseAddress(true);
        door.bind(new InetSocketAddress(PORT));
        bell = new DatagramSocket(null);
        bell.setReuseAddress(true);
        bell.bind(new InetSocketAddress(PORT));
        new Thread(this::welcome, "door").start();
        new Thread(this::answer, "bell").start();
    }

    private static void makeKey() throws GeneralSecurityException {
        KeyPairGenerator maker = KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_EC, "AndroidKeyStore");
        Calendar until = Calendar.getInstance();
        until.add(Calendar.YEAR, 25);
        maker.initialize(new KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_SIGN)
                .setAlgorithmParameterSpec(new ECGenParameterSpec("secp256r1"))
                .setDigests(KeyProperties.DIGEST_NONE, KeyProperties.DIGEST_SHA256,
                        KeyProperties.DIGEST_SHA384, KeyProperties.DIGEST_SHA512)
                .setCertificateNotAfter(until.getTime())
                .build());
        maker.generateKeyPair();
    }

    static String newCode() {
        return String.format("%06d", new SecureRandom().nextInt(1_000_000));
    }

    static String name() {
        String maker = Build.MANUFACTURER, model = Build.MODEL;
        return model.toLowerCase().startsWith(maker.toLowerCase()) ? model
                : maker.substring(0, 1).toUpperCase() + maker.substring(1) + " " + model;
    }

    /** Names of the paired computers separated by commas, or an empty string. */
    static String computers(Context context) {
        Map<String, ?> all = context.getSharedPreferences("computers", Context.MODE_PRIVATE).getAll();
        StringBuilder names = new StringBuilder();
        for (Object name : all.values()) {
            names.append(names.length() > 0 ? ", " : "").append(name);
        }
        return names.toString();
    }

    void forget() {
        store.edit().clear().apply();
        drop(watcher);
        owner.changed();
    }

    void close() {
        closed = true;
        drop(watcher);
        try {
            door.close();
        } catch (IOException e) {
            Log.w(TAG, "door", e);
        }
        bell.close();
    }

    private static void drop(SSLSocket socket) {
        if (socket != null) {
            new Thread(() -> {      // TLS says goodbye over the network: not for the main thread
                try {
                    socket.close();
                } catch (IOException e) {
                    Log.w(TAG, "drop", e);
                }
            }).start();
        }
    }

    // --- "is there a phone here?" ---
    private void answer() {
        byte[] question = QUESTION.getBytes(StandardCharsets.UTF_8), buffer = new byte[64];
        while (!closed) {
            try {
                DatagramPacket packet = new DatagramPacket(buffer, buffer.length);
                bell.receive(packet);
                if (packet.getLength() != question.length
                        || !new String(buffer, 0, packet.getLength(), StandardCharsets.UTF_8).equals(QUESTION)) {
                    continue;
                }
                byte[] reply = new JSONObject().put("clapcast", 1).put("name", name())
                        .put("id", Pairing.hex(certificate).substring(0, 16)).put("port", PORT)
                        .put("pairing", code != null).toString().getBytes(StandardCharsets.UTF_8);
                bell.send(new DatagramPacket(reply, reply.length, packet.getSocketAddress()));
            } catch (IOException | JSONException e) {
                if (!closed) {
                    Log.w(TAG, "bell", e);
                    pause(500);
                }
            }
        }
    }

    // --- conversation ---
    private void welcome() {
        while (!closed) {
            try {
                SSLSocket guest = (SSLSocket) door.accept();
                if (!guests.tryAcquire()) {
                    guest.close();
                    continue;
                }
                new Thread(() -> {
                    try {
                        guest.setSoTimeout(15_000);
                        guest.setTcpNoDelay(true);
                        guest.setSendBufferSize(256 * 1024);
                        talk(guest);
                    } catch (IOException | JSONException | RuntimeException e) {
                        Log.i(TAG, "left: " + e);
                    } finally {
                        drop(guest);
                        guests.release();
                    }
                }, "guest").start();
            } catch (IOException e) {
                if (!closed) {
                    Log.w(TAG, "door", e);
                    pause(500);
                }
            }
        }
    }

    private static void pause(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    private void talk(SSLSocket guest) throws IOException, JSONException {
        DataInputStream in = new DataInputStream(guest.getInputStream());
        DataOutputStream out = new DataOutputStream(guest.getOutputStream());
        JSONObject hello = read(in);
        if (hello.has("pair")) {
            pair(hello, in, out);
        } else {
            String known = store.getString(Pairing.hex(Pairing.sha(
                    hello.optString("token").getBytes(StandardCharsets.UTF_8))), null);
            if (known == null) {
                say(out, new JSONObject().put("error", "token"));
            } else {
                say(out, new JSONObject().put("name", name()));
                show(guest, known, in, out);
            }
        }
    }

    private void pair(JSONObject hello, DataInputStream in, DataOutputStream out)
            throws IOException, JSONException {
        String now = code;
        if (now == null) {
            say(out, new JSONObject().put("error", "closed"));
            return;
        }
        Pairing pairing = new Pairing(now, certificate);
        String number = hello.getString("pair");
        if (number.length() > 512 || !pairing.meet(new BigInteger(number, 16))) {
            say(out, new JSONObject().put("error", "code"));
            return;
        }
        say(out, new JSONObject().put("pair", pairing.mine.toString(16)));
        byte[] proof = read(in).getString("proof").getBytes(StandardCharsets.UTF_8);
        byte[] right = Pairing.hex(pairing.proof("computer")).getBytes(StandardCharsets.UTF_8);
        synchronized (this) {       // one guess at a time, however many connections there are
            if (!MessageDigest.isEqual(proof, right) || !now.equals(code)) {
                pause(1000);
                if (now.equals(code) && ++wrong >= TRIES) {     // somebody is guessing: show another code
                    wrong = 0;
                    code = null;
                    owner.changed();
                }
                say(out, new JSONObject().put("error", "code"));
                return;
            }
            wrong = 0;
            byte[] secret = new byte[32];
            new SecureRandom().nextBytes(secret);
            String token = Pairing.hex(secret), who = hello.optString("name", "PC");
            store.edit().putString(Pairing.hex(Pairing.sha(token.getBytes(StandardCharsets.UTF_8))),
                    who.substring(0, Math.min(40, who.length()))).apply();
            code = null;
            say(out, new JSONObject().put("proof", Pairing.hex(pairing.proof("phone")))
                    .put("token", token).put("name", name()));
        }
        owner.changed();
    }

    /** The camera is on exactly while the computer stays connected. */
    private void show(SSLSocket guest, String who, DataInputStream in, DataOutputStream out)
            throws IOException {
        SSLSocket before = watcher;
        watcher = guest;
        watching = who;
        drop(before);
        owner.changed();
        AtomicInteger waiting = new AtomicInteger();
        FrameBox box = new FrameBox();
        Eye eye = new Eye(context, front(context), new Eye.Listener() {
            @Override
            public boolean ready() {
                return waiting.get() < IN_FLIGHT;
            }

            @Override
            public void frame(byte[] jpeg, int turn) {
                waiting.incrementAndGet();
                box.put(jpeg, turn);
            }

            @Override
            public void lost(String why) {
                Log.w(TAG, "camera: " + why);
                box.fail(why);
            }
        });
        Thread writer = new Thread(() -> {
            try {
                while (box.next()) {
                    if (box.error != null) {
                        say(out, new JSONObject().put("error", "camera").put("text", box.error));
                        break;
                    }
                    out.writeByte('F');
                    out.writeInt(box.sent.length + 1);
                    out.writeByte(box.sentTurn);
                    out.write(box.sent);
                    out.flush();
                }
            } catch (IOException | JSONException e) {
                Log.i(TAG, "writer: " + e);
            }
            drop(guest);
        }, "writer");
        writer.start();
        try {
            while (true) {          // the computer confirms every frame, silence means it is gone
                int type = in.readUnsignedByte();
                in.skipBytes(Math.min(in.readInt(), 4096));
                if (type == 'A') {
                    waiting.decrementAndGet();
                }
            }
        } finally {
            eye.close();
            box.close();
            if (watcher == guest) {
                watcher = null;
                watching = null;
            }
            owner.changed();
        }
    }

    /** Frames on their way from the camera to the network. */
    private static final class FrameBox {
        private final java.util.ArrayDeque<Object[]> frames = new java.util.ArrayDeque<>();
        private boolean closed;
        private String failure;
        byte[] sent;
        int sentTurn;
        String error;

        synchronized void put(byte[] jpeg, int turn) {
            frames.add(new Object[] {jpeg, turn});
            notifyAll();
        }

        synchronized void fail(String why) {
            failure = why;
            notifyAll();
        }

        synchronized void close() {
            closed = true;
            notifyAll();
        }

        synchronized boolean next() {
            while (!closed && failure == null && frames.isEmpty()) {
                try {
                    wait();
                } catch (InterruptedException e) {
                    return false;
                }
            }
            if (closed) {
                return false;
            }
            error = failure;
            if (error == null) {
                Object[] frame = frames.remove();
                sent = (byte[]) frame[0];
                sentTurn = (int) frame[1];
            }
            return true;
        }
    }

    static boolean front(Context context) {
        return context.getSharedPreferences("settings", Context.MODE_PRIVATE).getBoolean("front", true);
    }

    private static JSONObject read(DataInputStream in) throws IOException, JSONException {
        int type = in.readUnsignedByte(), size = in.readInt();
        if (type != 'J' || size < 0 || size > 4096) {
            throw new IOException("unexpected message");
        }
        byte[] data = new byte[size];
        in.readFully(data);
        return new JSONObject(new String(data, StandardCharsets.UTF_8));
    }

    private static void say(DataOutputStream out, JSONObject message) throws IOException {
        byte[] data = message.toString().getBytes(StandardCharsets.UTF_8);
        out.writeByte('J');
        out.writeInt(data.length);
        out.write(data);
        out.flush();
    }
}

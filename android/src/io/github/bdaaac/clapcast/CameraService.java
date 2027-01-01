package io.github.bdaaac.clapcast;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.util.Log;

/** Keeps the phone reachable while the screen is off. The camera itself is on only for a computer. */
public final class CameraService extends Service {
    private static final String CHANNEL = "camera", STOP = "stop";

    static volatile CameraService running;
    static Runnable onChange;       // the open screen, main thread only

    Server server;
    private PowerManager.WakeLock awake;
    private WifiManager.MulticastLock hearing;
    private WifiManager.WifiLock fast;
    private final Handler main = new Handler(Looper.getMainLooper());

    static void start(Context context) {
        context.startForegroundService(new Intent(context, CameraService.class));
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent != null && STOP.equals(intent.getAction())) {
            stopSelf();
            return START_NOT_STICKY;
        }
        try {
            if (Build.VERSION.SDK_INT >= 30) {
                startForeground(1, notification(), ServiceInfo.FOREGROUND_SERVICE_TYPE_CAMERA);
            } else {
                startForeground(1, notification());
            }
            if (server == null) {
                server = new Server(this, () -> main.post(this::changed));
                hold();
                running = this;
            }
        } catch (Exception e) {     // no permission yet, or the port is taken
            Log.e("Clapcast", "start", e);
            stopSelf();
        }
        changed();
        return START_NOT_STICKY;
    }

    @SuppressWarnings("deprecation")    // the newer mode works only with the screen on
    private void hold() {
        awake = getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "clapcast:wait");
        awake.acquire();
        WifiManager wifi = getApplicationContext().getSystemService(WifiManager.class);
        hearing = wifi.createMulticastLock("clapcast");
        hearing.acquire();
        fast = wifi.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "clapcast");
        fast.setReferenceCounted(false);
    }

    private void changed() {
        if (server != null) {
            if (server.watching != null) {
                fast.acquire();
            } else {
                fast.release();
            }
            getSystemService(NotificationManager.class).notify(1, notification());
        }
        if (onChange != null) {
            onChange.run();
        }
    }

    private Notification notification() {
        getSystemService(NotificationManager.class).createNotificationChannel(
                new NotificationChannel(CHANNEL, getString(R.string.channel), NotificationManager.IMPORTANCE_LOW));
        PendingIntent open = PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class),
                PendingIntent.FLAG_IMMUTABLE);
        PendingIntent stop = PendingIntent.getService(this, 1,
                new Intent(this, CameraService.class).setAction(STOP), PendingIntent.FLAG_IMMUTABLE);
        boolean on = server != null && server.watching != null;
        return new Notification.Builder(this, CHANNEL)
                .setSmallIcon(R.drawable.ic_eye)
                .setContentTitle(getString(on ? R.string.watching : R.string.waiting))
                .setContentIntent(open)
                .setOngoing(true)
                .addAction(new Notification.Action.Builder(null, getString(R.string.stop), stop).build())
                .build();
    }

    @Override
    public void onDestroy() {
        running = null;
        if (server != null) {
            server.close();
            fast.release();
            hearing.release();
            awake.release();
            server = null;
        }
        changed();
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}

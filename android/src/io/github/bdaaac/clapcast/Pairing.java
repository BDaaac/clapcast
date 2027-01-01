package io.github.bdaaac.clapcast;

import java.io.ByteArrayOutputStream;
import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * Pairing with a short code (SPAKE2). The code itself is never sent, and somebody who listens or
 * stands in the middle gets one guess per attempt. The same steps are in phone.py on the computer.
 */
final class Pairing {
    /** 2048-bit MODP group, RFC 3526. */
    static final BigInteger P = new BigInteger(
            "FFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74020BBEA63B139B22514A0879"
            + "8E3404DDEF9519B3CD3A431B302B0A6DF25F14374FE1356D6D51C245E485B576625E7EC6F44C42E9A637ED6B"
            + "0BFF5CB6F406B7EDEE386BFB5A899FA5AE9F24117C4B1FE649286651ECE45B3DC2007CB8A163BF0598DA4836"
            + "1C55D39A69163FA8FD24CF5F83655D23DCA3AD961C62F356208552BB9ED529077096966D670C354E4ABC9804"
            + "F1746C08CA18217C32905E462E36CE3BE39E772C180E86039B2783A2EC07A28FB5C55DF06F4C52C9DE2BCBF6"
            + "955817183995497CEA956AE515D2261898FA051015728E5A8AACAA68FFFFFFFFFFFFFFFF", 16);
    static final BigInteger G = BigInteger.valueOf(2);
    static final BigInteger M = point("clapcast computer"), N = point("clapcast phone");

    private final BigInteger w, y;
    private final byte[] certificate;
    final BigInteger mine;
    private byte[] key;

    Pairing(String code, byte[] certificate) {
        this.certificate = certificate;
        w = new BigInteger(1, sha(("clapcast code " + code).getBytes(StandardCharsets.UTF_8)));
        y = new BigInteger(512, new SecureRandom());
        mine = G.modPow(y, P).multiply(N.modPow(w, P)).mod(P);
    }

    /** Takes the computer's number. False if it is not a proper one. */
    boolean meet(BigInteger theirs) {
        if (theirs.compareTo(BigInteger.ONE) <= 0 || theirs.compareTo(P.subtract(BigInteger.ONE)) >= 0) {
            return false;
        }
        BigInteger shared = theirs.multiply(M.modPow(w, P).modInverse(P)).mod(P).modPow(y, P);
        ByteArrayOutputStream all = new ByteArrayOutputStream();
        all.write(certificate, 0, certificate.length);
        for (BigInteger n : new BigInteger[] {theirs, mine, shared, w}) {
            byte[] b = fixed(n);
            all.write(b, 0, b.length);
        }
        key = sha(all.toByteArray());
        return true;
    }

    byte[] proof(String side) {
        return hmac(key, side);
    }

    static byte[] hmac(byte[] key, String text) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(key, "HmacSHA256"));
            return mac.doFinal(text.getBytes(StandardCharsets.UTF_8));
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    private static BigInteger point(String name) {
        ByteArrayOutputStream all = new ByteArrayOutputStream();
        for (int i = 0; i < 9; i++) {
            byte[] b = sha((name + i).getBytes(StandardCharsets.UTF_8));
            all.write(b, 0, b.length);
        }
        return new BigInteger(1, all.toByteArray()).modPow(BigInteger.valueOf(2), P);
    }

    private static byte[] fixed(BigInteger n) {
        byte[] raw = n.toByteArray(), out = new byte[256];
        int size = Math.min(raw.length, 256);
        System.arraycopy(raw, raw.length - size, out, 256 - size, size);
        return out;
    }

    static byte[] sha(byte[] data) {
        try {
            return MessageDigest.getInstance("SHA-256").digest(data);
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    static String hex(byte[] data) {
        StringBuilder s = new StringBuilder();
        for (byte b : data) {
            s.append(String.format("%02x", b));
        }
        return s.toString();
    }
}

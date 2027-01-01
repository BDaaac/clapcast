package io.github.bdaaac.clapcast;

import android.annotation.SuppressLint;
import android.content.Context;
import android.graphics.ImageFormat;
import android.graphics.Rect;
import android.graphics.YuvImage;
import android.hardware.camera2.CameraAccessException;
import android.hardware.camera2.CameraCaptureSession;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraDevice;
import android.hardware.camera2.CameraManager;
import android.hardware.camera2.CaptureRequest;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.Image;
import android.media.ImageReader;
import android.os.Handler;
import android.os.HandlerThread;
import android.util.Range;
import android.util.Size;
import android.view.OrientationEventListener;
import java.io.ByteArrayOutputStream;
import java.nio.ByteBuffer;
import java.util.Collections;

/** The phone camera: JPEG frames about 1280x720 while it is open. */
final class Eye {
    interface Listener {
        /** Whether the computer has time for one more frame. */
        boolean ready();

        /** turn: how many times to rotate the picture 90° clockwise. */
        void frame(byte[] jpeg, int turn);

        void lost(String why);
    }

    private static final int WIDTH = 1280, HEIGHT = 720, QUALITY = 75;

    private final Listener listener;
    private final HandlerThread thread = new HandlerThread("eye");
    private final Handler handler;
    private final OrientationEventListener tilt;
    private volatile int device;        // how the phone is turned: 0, 90, 180, 270
    private volatile boolean closed;
    private CameraDevice camera;
    private ImageReader reader;
    private int sensor;
    private boolean front;
    private byte[] nv21;
    private byte[] rowU = new byte[0], rowV = new byte[0];

    Eye(Context context, boolean wantFront, Listener listener) {
        this.listener = listener;
        thread.start();
        handler = new Handler(thread.getLooper());
        tilt = new OrientationEventListener(context) {
            @Override
            public void onOrientationChanged(int degrees) {
                if (degrees != ORIENTATION_UNKNOWN) {   // lying flat: keep the last one
                    device = (degrees + 45) / 90 * 90 % 360;
                }
            }
        };
        tilt.enable();
        CameraManager manager = context.getSystemService(CameraManager.class);
        handler.post(() -> open(manager, wantFront));
    }

    @SuppressLint("MissingPermission")
    private void open(CameraManager manager, boolean wantFront) {
        try {
            String chosen = null;
            for (String id : manager.getCameraIdList()) {
                Integer facing = manager.getCameraCharacteristics(id).get(CameraCharacteristics.LENS_FACING);
                boolean isFront = facing != null && facing == CameraCharacteristics.LENS_FACING_FRONT;
                if (chosen == null || (isFront == wantFront && front != wantFront)) {
                    chosen = id;
                    front = isFront;
                }
            }
            if (chosen == null) {
                fail("no camera");
                return;
            }
            CameraCharacteristics about = manager.getCameraCharacteristics(chosen);
            Integer turned = about.get(CameraCharacteristics.SENSOR_ORIENTATION);
            sensor = turned == null ? 0 : turned;
            Size size = size(about.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP));
            Range<Integer> speed = speed(about.get(CameraCharacteristics.CONTROL_AE_AVAILABLE_TARGET_FPS_RANGES));
            reader = ImageReader.newInstance(size.getWidth(), size.getHeight(), ImageFormat.YUV_420_888, 3);
            reader.setOnImageAvailableListener(this::image, handler);
            manager.openCamera(chosen, new CameraDevice.StateCallback() {
                @Override
                public void onOpened(CameraDevice device) {
                    camera = device;
                    if (closed) {
                        device.close();
                    } else {
                        begin(device, speed);
                    }
                }

                @Override
                public void onDisconnected(CameraDevice device) {
                    device.close();
                    fail("taken by another app");
                }

                @Override
                public void onError(CameraDevice device, int error) {
                    device.close();
                    fail("camera error " + error);
                }
            }, handler);
        } catch (CameraAccessException | RuntimeException e) {
            fail(String.valueOf(e.getMessage()));
        }
    }

    @SuppressWarnings("deprecation")    // the replacement needs Android 9
    private void begin(CameraDevice device, Range<Integer> speed) {
        try {
            CaptureRequest.Builder request = device.createCaptureRequest(CameraDevice.TEMPLATE_RECORD);
            request.addTarget(reader.getSurface());
            request.set(CaptureRequest.CONTROL_AF_MODE, CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_VIDEO);
            if (speed != null) {
                request.set(CaptureRequest.CONTROL_AE_TARGET_FPS_RANGE, speed);
            }
            device.createCaptureSession(Collections.singletonList(reader.getSurface()),
                    new CameraCaptureSession.StateCallback() {
                        @Override
                        public void onConfigured(CameraCaptureSession session) {
                            try {
                                if (!closed) {
                                    session.setRepeatingRequest(request.build(), null, handler);
                                }
                            } catch (CameraAccessException | RuntimeException e) {
                                fail(String.valueOf(e.getMessage()));
                            }
                        }

                        @Override
                        public void onConfigureFailed(CameraCaptureSession session) {
                            fail("camera setup failed");
                        }
                    }, handler);
        } catch (CameraAccessException | RuntimeException e) {
            fail(String.valueOf(e.getMessage()));
        }
    }

    private void fail(String why) {
        if (!closed) {
            listener.lost(why);
        }
    }

    /** The widest picture not larger than 1280x720, preferably 16:9. */
    private static Size size(StreamConfigurationMap map) {
        Size best = null;
        for (Size s : map.getOutputSizes(ImageFormat.YUV_420_888)) {
            if (s.getWidth() <= WIDTH && s.getHeight() <= 960 && (best == null || rank(s) > rank(best))) {
                best = s;
            }
        }
        return best == null ? new Size(640, 480) : best;
    }

    private static int rank(Size s) {
        boolean wide = s.getWidth() * HEIGHT == s.getHeight() * WIDTH;
        return s.getWidth() * 2 + (wide ? 1 : 0);
    }

    /** Up to 30 frames, slower in the dark so that the picture stays bright. */
    private static Range<Integer> speed(Range<Integer>[] all) {
        Range<Integer> best = null;
        for (Range<Integer> r : all == null ? new Range[0] : all) {
            if (r.getUpper() <= 30 && r.getUpper() >= 15 && (best == null || r.getUpper() > best.getUpper()
                    || (r.getUpper().equals(best.getUpper()) && r.getLower() >= 10
                        && (best.getLower() < 10 || r.getLower() < best.getLower())))) {
                best = r;
            }
        }
        return best;
    }

    private void image(ImageReader from) {
        try (Image image = from.acquireLatestImage()) {
            if (image == null || closed || !listener.ready()) {
                return;
            }
            int w = image.getWidth(), h = image.getHeight();
            ByteArrayOutputStream out = new ByteArrayOutputStream(160_000);
            new YuvImage(pack(image, w, h), ImageFormat.NV21, w, h, null)
                    .compressToJpeg(new Rect(0, 0, w, h), QUALITY, out);
            int turn = (sensor + (front ? 360 - device : device)) % 360 / 90;
            listener.frame(out.toByteArray(), turn);
        } catch (IllegalStateException e) {
            // the reader was closed a moment ago
        }
    }

    private byte[] pack(Image image, int w, int h) {
        int size = w * h * 3 / 2;
        if (nv21 == null || nv21.length != size) {
            nv21 = new byte[size];
        }
        Image.Plane luma = image.getPlanes()[0];
        ByteBuffer y = luma.getBuffer();
        for (int row = 0; row < h; row++) {
            y.position(row * luma.getRowStride());
            y.get(nv21, row * w, w);
        }
        Image.Plane u = image.getPlanes()[1], v = image.getPlanes()[2];
        int step = u.getPixelStride(), length = (w / 2 - 1) * step + 1, to = w * h;
        if (rowU.length < length) {
            rowU = new byte[length];
            rowV = new byte[length];
        }
        ByteBuffer ub = u.getBuffer(), vb = v.getBuffer();
        for (int row = 0; row < h / 2; row++) {
            ub.position(row * u.getRowStride());
            ub.get(rowU, 0, length);
            vb.position(row * v.getRowStride());
            vb.get(rowV, 0, length);
            for (int i = 0; i < length; i += step) {
                nv21[to++] = rowV[i];
                nv21[to++] = rowU[i];
            }
        }
        return nv21;
    }

    void close() {
        closed = true;
        tilt.disable();
        handler.post(() -> {
            if (camera != null) {
                camera.close();
            }
            if (reader != null) {
                reader.close();
            }
            thread.quitSafely();
        });
    }
}

package io.github.bdaaac.clapcast;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.ConnectivityManager;
import android.net.LinkAddress;
import android.net.LinkProperties;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.net.Inet4Address;
import java.util.ArrayList;

/** One screen: Reina asleep or awake, the pairing code and a few buttons. */
public final class MainActivity extends Activity {
    private static final int INK = 0xff08090d, PAPER = 0xfff5f0e6, PINK = 0xffcf2468, YELLOW = 0xffeebf45,
            CYAN = 0xff58b9c9;

    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable tick = new Runnable() {      // Wi-Fi comes and goes without telling us
        @Override
        public void run() {
            render();
            handler.postDelayed(this, 3000);
        }
    };
    private LinearLayout page;
    private ImageView reina;
    private TextView title, hint, code, note;
    private Button main, another, forget, side, dark, battery, stop;
    private TextView curtain;
    private boolean adding;         // the code is shown though a computer is already paired
    private boolean off;            // turned off by the button
    private boolean asked;
    private boolean visible;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        build();
        askPermissions();
    }

    private void askPermissions() {
        ArrayList<String> want = new ArrayList<>();
        if (!allowed()) {
            want.add(Manifest.permission.CAMERA);
        }
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED) {
            want.add(Manifest.permission.POST_NOTIFICATIONS);
        }
        if (!want.isEmpty()) {
            requestPermissions(want.toArray(new String[0]), 1);
        }
    }

    private boolean allowed() {
        return checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED;
    }

    @Override
    public void onRequestPermissionsResult(int request, String[] names, int[] results) {
        asked = true;
        wake();
    }

    @Override
    protected void onResume() {
        super.onResume();
        visible = true;
        CameraService.onChange = this::render;
        wake();
        handler.post(tick);
    }

    @Override
    protected void onPause() {
        visible = false;
        handler.removeCallbacks(tick);
        CameraService.onChange = null;
        CameraService service = CameraService.running;
        if (service != null) {
            service.server.code = null;     // no pairing while nobody sees the code
        }
        super.onPause();
    }

    private void wake() {
        if (visible && allowed() && !off && CameraService.running == null) {
            CameraService.start(this);
        }
        render();
    }

    // --- look ---
    private int dp(float v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }

    private TextView text(float size, int color, boolean loud) {
        TextView t = new TextView(this);
        t.setTextSize(size);
        t.setTextColor(color);
        t.setGravity(Gravity.CENTER);
        if (loud) {
            t.setTypeface(Typeface.create("sans-serif-condensed", Typeface.BOLD_ITALIC));
        }
        return t;
    }

    private Button button(int color, int ink, Runnable action) {
        Button b = new Button(this);
        GradientDrawable shape = new GradientDrawable();
        shape.setColor(color);
        shape.setStroke(dp(2), INK);
        b.setBackground(shape);
        b.setTextColor(ink);
        b.setTextSize(16);
        b.setTypeface(Typeface.create("sans-serif-condensed", Typeface.BOLD_ITALIC));
        b.setMinHeight(dp(48));
        b.setOnClickListener(v -> action.run());
        return b;
    }

    @SuppressLint("SetTextI18n")
    private void build() {
        reina = new ImageView(this);
        reina.setAdjustViewBounds(true);
        title = text(30, Color.WHITE, true);
        hint = text(16, PAPER, false);
        code = text(56, YELLOW, true);
        code.setLetterSpacing(0.12f);
        code.setTextIsSelectable(false);
        note = text(13, 0xffb9aede, false);
        main = button(PINK, Color.WHITE, this::mainAction);
        another = button(PAPER, INK, () -> {
            adding = !adding;
            render();
        });
        side = button(PAPER, INK, () -> {
            SharedPreferences settings = getSharedPreferences("settings", MODE_PRIVATE);
            settings.edit().putBoolean("front", !Server.front(this)).apply();
            render();
        });
        dark = button(CYAN, INK, () -> dim(true));
        battery = button(YELLOW, INK, this::askBattery);
        forget = button(PAPER, INK, () -> {
            if (CameraService.running != null) {
                CameraService.running.server.forget();
            }
            adding = false;
            render();
        });
        stop = button(PAPER, INK, () -> {
            off = true;
            stopService(new Intent(this, CameraService.class));
            render();
        });

        page = new LinearLayout(this);
        page.setGravity(Gravity.CENTER);
        page.setPadding(dp(24), dp(16), dp(24), dp(16));
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.addView(page);
        curtain = text(14, 0xff2a2a33, false);
        curtain.setBackgroundColor(Color.BLACK);
        curtain.setText(R.string.dark_hint);
        curtain.setVisibility(View.GONE);
        curtain.setOnClickListener(v -> dim(false));
        FrameLayout root = new FrameLayout(this);
        root.setFitsSystemWindows(true);
        root.addView(scroll);
        root.addView(curtain, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);
        arrange();
    }

    /** Portrait: Reina above the text. On its side: next to it. */
    private void arrange() {
        boolean wide = getResources().getConfiguration().orientation == Configuration.ORIENTATION_LANDSCAPE;
        page.removeAllViews();
        page.setOrientation(wide ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
        LinearLayout words = new LinearLayout(this);
        words.setOrientation(LinearLayout.VERTICAL);
        words.setGravity(Gravity.CENTER);
        for (View v : new View[] {title, hint, code, note, main, dark, battery, side, another, forget, stop}) {
            if (v.getParent() != null) {
                ((LinearLayout) v.getParent()).removeView(v);
            }
            LinearLayout.LayoutParams place = new LinearLayout.LayoutParams(-1, -2);
            place.topMargin = dp(v instanceof Button ? 10 : 6);
            words.addView(v, place);
        }
        page.addView(reina, new LinearLayout.LayoutParams(wide ? 0 : dp(230), wide ? -2 : dp(230), wide ? 0.8f : 0));
        page.addView(words, new LinearLayout.LayoutParams(wide ? 0 : -1, -2, wide ? 1 : 0));
    }

    @Override
    public void onConfigurationChanged(Configuration now) {
        super.onConfigurationChanged(now);
        arrange();
    }

    private static void show(View v, boolean on) {
        v.setVisibility(on ? View.VISIBLE : View.GONE);
    }

    private void render() {
        CameraService service = CameraService.running;
        boolean on = service != null, allowed = allowed();
        String computers = Server.computers(this), address = address();
        boolean watching = on && service.server.watching != null;
        boolean pairing = on && (computers.isEmpty() || adding);
        if (on) {
            Server server = service.server;
            if (!pairing || !visible) {
                server.code = null;
            } else if (server.code == null) {
                if (adding && !computers.equals(known)) {       // the new computer has just been added
                    adding = pairing = false;
                } else {
                    server.code = Server.newCode();
                }
            }
            if (pairing) {
                String c = server.code;
                code.setText(c == null ? "" : c.substring(0, 3) + " " + c.substring(3));
            }
        }
        known = computers;
        reina.setImageResource(watching ? R.drawable.reina_awake : R.drawable.reina_asleep);
        title.setText(!allowed ? R.string.need_camera : !on ? R.string.stopped
                : watching ? R.string.watching : pairing ? R.string.pair : R.string.waiting);
        hint.setText(!allowed ? getString(R.string.need_camera_hint) : !on ? getString(R.string.stopped_hint)
                : watching ? getString(R.string.watching_hint, service.server.watching)
                : pairing ? getString(R.string.pair_hint) : getString(R.string.waiting_hint));
        note.setText(address == null ? getString(R.string.no_wifi)
                : pairing ? getString(R.string.address, address) : getString(R.string.paired, computers));
        main.setText(allowed ? R.string.start : R.string.allow);
        side.setText(Server.front(this) ? R.string.front : R.string.back);
        another.setText(adding ? R.string.hide_code : R.string.add_computer);
        dark.setText(R.string.dark);
        battery.setText(R.string.battery);
        forget.setText(R.string.forget);
        stop.setText(R.string.stop);
        show(code, pairing);
        show(note, on);
        show(main, !on);
        for (View v : new View[] {side, stop}) {
            show(v, on);
        }
        show(dark, on && !pairing);
        show(battery, on && !getSystemService(PowerManager.class).isIgnoringBatteryOptimizations(getPackageName()));
        show(another, on && !computers.isEmpty());
        show(forget, on && !computers.isEmpty());
        keepScreen(pairing || curtain.getVisibility() == View.VISIBLE);
    }

    private String known = "";

    private void mainAction() {
        off = false;
        if (!allowed()) {
            if (asked && !shouldShowRequestPermissionRationale(Manifest.permission.CAMERA)) {
                startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                        Uri.fromParts("package", getPackageName(), null)));
            } else {
                askPermissions();
            }
        }
        wake();
    }

    @SuppressLint("BatteryLife")
    private void askBattery() {
        startActivity(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,
                Uri.fromParts("package", getPackageName(), null)));
    }

    /** For phones that stop the camera when the screen goes off: black, but still on. */
    private void dim(boolean on) {
        show(curtain, on);
        WindowManager.LayoutParams window = getWindow().getAttributes();
        window.screenBrightness = on ? 0.01f : WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE;
        getWindow().setAttributes(window);
        render();
    }

    private void keepScreen(boolean on) {
        if (on) {
            getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        } else {
            getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        }
    }

    /** The address in the home network, or null without one. */
    private String address() {
        ConnectivityManager networks = getSystemService(ConnectivityManager.class);
        for (Network network : networks.getAllNetworks()) {
            NetworkCapabilities can = networks.getNetworkCapabilities(network);
            LinkProperties link = networks.getLinkProperties(network);
            if (can == null || link == null || !(can.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)
                    || can.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET))) {
                continue;
            }
            for (LinkAddress a : link.getLinkAddresses()) {
                if (a.getAddress() instanceof Inet4Address) {
                    return a.getAddress().getHostAddress();
                }
            }
        }
        return null;
    }
}

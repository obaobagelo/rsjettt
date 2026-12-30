package com.jettspace.gamespace;

import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.drawable.GradientDrawable;
import android.hardware.display.DisplayManager;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.view.Display;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.util.TreeMap;
import java.util.function.IntConsumer;

/** Pilihan refresh rate di atas game. Hanya API resmi Android; game tidak disentuh. */
public final class HzPicker {
    private static View window;
    private static final Handler handler = new Handler(Looper.getMainLooper());

    private static Display display(Context c) {
        return c.getSystemService(DisplayManager.class).getDisplay(Display.DEFAULT_DISPLAY);
    }

    /** Refresh rate yang didukung pada resolusi yang sedang dipakai. */
    private static TreeMap<Integer, Display.Mode> modes(Context c) {
        Display.Mode now = display(c).getMode();
        TreeMap<Integer, Display.Mode> found = new TreeMap<>();
        for (Display.Mode m : display(c).getSupportedModes()) {
            if (m.getPhysicalWidth() == now.getPhysicalWidth() && m.getPhysicalHeight() == now.getPhysicalHeight()) {
                found.put(Math.round(m.getRefreshRate()), m);
            }
        }
        return found;
    }

    public static Display.Mode find(Context c, int hz) {
        return hz == 0 ? null : modes(c).get(hz);
    }

    /** Angka yang benar-benar dipakai layar saat ini. */
    public static int actual(Context c) {
        return Math.round(display(c).getRefreshRate());
    }

    public static boolean on(Context c, int chosen) {
        return chosen != 0 && actual(c) == chosen;
    }

    public static void close() {
        handler.removeCallbacksAndMessages(null);
        if (window == null) return;
        try {
            window.getContext().getSystemService(WindowManager.class).removeView(window);
        } catch (RuntimeException ignored) {
            // Jendela sudah dilepas sistem.
        }
        window = null;
    }

    public static void show(final Context c, int chosen, final IntConsumer pick) {
        close();
        final float d = c.getResources().getDisplayMetrics().density;
        LinearLayout card = new LinearLayout(c) {
            @Override
            public boolean onTouchEvent(MotionEvent e) {
                if (e.getAction() == MotionEvent.ACTION_OUTSIDE) HzPicker.close();
                return true;
            }
        };
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding((int) (16 * d), (int) (10 * d), (int) (16 * d), (int) (10 * d));
        card.setBackground(box(Color.argb(240, 0, 0, 0), 14 * d, d));

        card.addView(text(c, "REFRESH RATE  •  layar sekarang " + actual(c) + " Hz", 13, Color.WHITE));
        TreeMap<Integer, Display.Mode> modes = modes(c);
        LinearLayout row = new LinearLayout(c);
        row.addView(button(c, "Otomatis", chosen == 0, new Runnable() {
            public void run() {
                pick.accept(0);
                close();
            }
        }));
        for (final int hz : modes.keySet()) {
            row.addView(button(c, hz + " Hz", chosen == hz, new Runnable() {
                public void run() {
                    pick.accept(hz);
                    close();
                    check(c, hz);
                }
            }));
        }
        card.addView(row);
        card.addView(text(c, modes.size() < 2
                ? "HP ini hanya melaporkan satu refresh rate, jadi tidak bisa diubah."
                : "Ini permintaan ke Android. HP atau game bisa menolaknya.", 11, Color.LTGRAY));
        LinearLayout foot = new LinearLayout(c);
        foot.addView(button(c, "Setelan layar HP", false, new Runnable() {
            public void run() {
                close();
                try {
                    c.startActivity(new Intent(Settings.ACTION_DISPLAY_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                } catch (RuntimeException e) {
                    toast(c, "Setelan layar tidak bisa dibuka");
                }
            }
        }));
        foot.addView(button(c, "Tutup", false, new Runnable() {
            public void run() {
                close();
            }
        }));
        card.addView(foot);

        WindowManager.LayoutParams lp = new WindowManager.LayoutParams(-2, -2,
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL
                        | WindowManager.LayoutParams.FLAG_WATCH_OUTSIDE_TOUCH,
                PixelFormat.TRANSLUCENT);
        lp.gravity = Gravity.CENTER;
        c.getSystemService(WindowManager.class).addView(card, lp);
        window = card;
    }

    /** Setelah diminta, periksa layar dan laporkan apa adanya. */
    private static void check(final Context c, final int wanted) {
        handler.postDelayed(new Runnable() {
            public void run() {
                int now = actual(c);
                toast(c, now == wanted
                        ? "Layar sekarang " + now + " Hz"
                        : "Ditolak HP/game: layar tetap " + now + " Hz. Coba ubah di Setelan layar HP.");
            }
        }, 2000);
    }

    private static void toast(Context c, String message) {
        Toast.makeText(c, message, Toast.LENGTH_LONG).show();
    }

    private static GradientDrawable box(int color, float radius, float d) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(radius);
        g.setStroke(Math.max(1, (int) d), Color.argb(160, 255, 255, 255));
        return g;
    }

    private static TextView text(Context c, String value, int size, int color) {
        TextView t = new TextView(c);
        t.setText(value);
        t.setTextSize(size);
        t.setTextColor(color);
        int p = (int) (4 * c.getResources().getDisplayMetrics().density);
        t.setPadding(p, p, p, p);
        return t;
    }

    private static View button(Context c, String label, boolean on, final Runnable action) {
        float d = c.getResources().getDisplayMetrics().density;
        TextView t = text(c, label, 13, on ? Color.BLACK : Color.WHITE);
        t.setGravity(Gravity.CENTER);
        t.setPadding((int) (14 * d), (int) (10 * d), (int) (14 * d), (int) (10 * d));
        t.setBackground(box(on ? Color.WHITE : Color.argb(60, 255, 255, 255), 8 * d, d));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
        lp.setMargins((int) (3 * d), (int) (3 * d), (int) (3 * d), (int) (3 * d));
        t.setLayoutParams(lp);
        t.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                action.run();
            }
        });
        return t;
    }
}

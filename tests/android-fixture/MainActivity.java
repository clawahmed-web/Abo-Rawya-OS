package org.aborawya.fixture;

import android.app.Activity;
import android.os.Bundle;
import android.util.Log;
import android.widget.TextView;

public final class MainActivity extends Activity {
    @Override public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        TextView view = new TextView(this);
        view.setText("Abo Rawya Android fixture");
        setContentView(view);
        Log.i("RawyaFixture", "RAWYA_ANDROID_ACTIVITY_READY");
    }
}

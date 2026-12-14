package br.com.palcoemcena.mobile;

import android.app.Activity;
import android.graphics.Color;
import android.os.Bundle;
import android.view.ViewGroup;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONObject;

public final class MainActivity extends Activity {
    private volatile WebView webView;
    private MobileApiBridge apiBridge;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);

        webView = new WebView(this);
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(false);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);

        webView.setBackgroundColor(Color.rgb(245, 245, 245));
        webView.setWebChromeClient(new WebChromeClient());
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(
                    WebView view,
                    WebResourceRequest request
            ) {
                return !request.getUrl().toString().startsWith("file:///android_asset/");
            }
        });
        apiBridge = new MobileApiBridge(this, this::deliverSyncResult);
        webView.addJavascriptInterface(apiBridge, "PalcoAndroid");
        setContentView(webView, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));
        webView.loadUrl("file:///android_asset/index.html");
    }

    private void deliverSyncResult(int requestId, String result) {
        WebView currentWebView = webView;
        if (currentWebView == null) {
            return;
        }

        String script = "window.__palcoAndroidResolve("
                + requestId
                + ", "
                + JSONObject.quote(result)
                + ");";
        currentWebView.post(() -> {
            if (webView != null) {
                webView.evaluateJavascript(script, null);
            }
        });
    }

    @Override
    protected void onDestroy() {
        if (apiBridge != null) {
            apiBridge.close();
            apiBridge = null;
        }
        if (webView != null) {
            webView.removeJavascriptInterface("PalcoAndroid");
            webView.stopLoading();
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}

package vn.devstudio.companion;
import android.app.Activity;
import android.app.AlertDialog;
import android.os.Bundle;
import android.graphics.Color;
import android.net.Uri;
import android.net.http.SslError;
import android.view.WindowInsets;
import android.webkit.*;
import android.widget.*;
import java.net.URI;
import java.util.Locale;

/** Native Android shell for a privately hosted Studio companion. No JS bridge or credential scraping. */
public final class MainActivity extends Activity {
 private WebView web; private LinearLayout root; private String origin;
 private static final int BG=Color.rgb(21,18,35), FG=Color.rgb(244,237,255);
 private static String validOrigin(String input) throws Exception {
  URI u=new URI(input.trim()); String host=u.getHost();
  if(!"https".equalsIgnoreCase(u.getScheme()) || host==null || u.getUserInfo()!=null || (u.getPort()!=-1 && u.getPort()!=443) || (u.getRawPath()!=null&&!u.getRawPath().isEmpty()&&!u.getRawPath().equals("/")) || u.getRawQuery()!=null || u.getRawFragment()!=null) throw new IllegalArgumentException();
  host=host.toLowerCase(Locale.ROOT); if(!host.endsWith(".ts.net") || host.length()<=7)throw new IllegalArgumentException(); return "https://"+host;
 }
 private int dp(float n){return (int)(getResources().getDisplayMetrics().density*n+0.5f);}
 @Override public void onCreate(Bundle b){super.onCreate(b);root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);root.setBackgroundColor(BG);setContentView(root);root.setOnApplyWindowInsetsListener((v,insets)->{if(android.os.Build.VERSION.SDK_INT>=30){android.graphics.Insets i=insets.getInsets(WindowInsets.Type.systemBars());v.setPadding(i.left,i.top,i.right,i.bottom);}return insets;});showConnect();}
 private void showConnect(){
  if(web!=null){web.destroy();web=null;}root.removeAllViews();
  LinearLayout box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(dp(24),dp(36),dp(24),dp(24));root.addView(box,new LinearLayout.LayoutParams(-1,-1));
  TextView title=new TextView(this);title.setText("Dev Studio\nCompanion");title.setTextColor(FG);title.setTextSize(29);box.addView(title);
  TextView hint=new TextView(this);hint.setText("Nhập địa chỉ HTTPS do Tailscale Serve cung cấp trên máy tính. Sau đó nhập mã ghép nối trong ứng dụng.");hint.setTextColor(Color.rgb(195,181,223));hint.setPadding(0,dp(14),0,dp(18));box.addView(hint);
  EditText url=new EditText(this);url.setSingleLine(true);url.setHint("https://may-tinh.tailnet.ts.net");url.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_VARIATION_URI);url.setText(getPreferences(MODE_PRIVATE).getString("origin",""));box.addView(url,new LinearLayout.LayoutParams(-1,dp(64)));
  Button connect=new Button(this);connect.setText("Kết nối thiết bị");box.addView(connect,new LinearLayout.LayoutParams(-1,dp(56)));connect.setOnClickListener(v->{try{origin=validOrigin(url.getText().toString());getPreferences(MODE_PRIVATE).edit().putString("origin",origin).apply();showWeb();}catch(Exception e){url.setError("Chỉ chấp nhận HTTPS *.ts.net, không có đường dẫn hoặc cổng tùy chỉnh.");}});
 }
 private boolean allowed(Uri u){return u!=null&&"https".equalsIgnoreCase(u.getScheme())&&u.getUserInfo()==null&&(u.getPort()==-1||u.getPort()==443)&&origin.equalsIgnoreCase("https://"+u.getHost());}
 private void showWeb(){root.removeAllViews();LinearLayout bar=new LinearLayout(this);bar.setPadding(dp(12),dp(5),dp(12),dp(5));TextView t=new TextView(this);t.setText("  Dev Studio  •  Companion");t.setTextColor(FG);t.setTextSize(14);bar.addView(t,new LinearLayout.LayoutParams(0,-2,1));Button disconnect=new Button(this);disconnect.setText("Đổi máy");disconnect.setOnClickListener(v->showConnect());bar.addView(disconnect);root.addView(bar);
  web=new WebView(this);web.setBackgroundColor(BG);WebSettings settings=web.getSettings();settings.setJavaScriptEnabled(true);settings.setDomStorageEnabled(true);settings.setAllowFileAccess(false);settings.setAllowContentAccess(false);settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);settings.setSafeBrowsingEnabled(true);settings.setSupportMultipleWindows(false);settings.setJavaScriptCanOpenWindowsAutomatically(false);WebView.setWebContentsDebuggingEnabled(false);CookieManager.getInstance().setAcceptThirdPartyCookies(web,false);
  web.setWebViewClient(new WebViewClient(){@Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){return !allowed(r.getUrl());}@Override public WebResourceResponse shouldInterceptRequest(WebView w,WebResourceRequest r){if(!allowed(r.getUrl()))return new WebResourceResponse("text/plain","UTF-8",403,"Forbidden",java.util.Collections.emptyMap(),new java.io.ByteArrayInputStream(new byte[0]));return null;}@Override public void onReceivedSslError(WebView w,SslErrorHandler h,SslError e){h.cancel();new AlertDialog.Builder(MainActivity.this).setTitle("Không xác minh được TLS").setMessage("Kiểm tra địa chỉ Tailscale và chứng chỉ. Ứng dụng không bỏ qua lỗi HTTPS.").setPositiveButton("OK",null).show();}});
  root.addView(web,new LinearLayout.LayoutParams(-1,0,1));web.loadUrl(origin+"/");
 }
 @Override protected void onDestroy(){if(web!=null)web.destroy();super.onDestroy();}
}

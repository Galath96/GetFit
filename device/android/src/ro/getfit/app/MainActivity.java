package ro.getfit.app;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.ActivityNotFoundException;
import android.net.Uri;
import android.os.Bundle;
import android.os.Build;
import android.view.View;
import android.view.WindowInsetsController;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import java.io.ByteArrayInputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.HashMap;
import java.util.Map;
import android.content.res.AssetFileDescriptor;
import java.io.InputStream;

/** Interfața și motorul Python sunt active locale. Aplicația nu cere INTERNET. */
public final class MainActivity extends Activity {
    private WebView web;
    private ValueCallback<Uri[]> chooser;
    private String backup;
    private static final String ORIGIN="https://appassets.androidplatform.net";
    private static final int IMPORT=10, EXPORT=11;
    private static final int SYSTEM_BAR_COLOR=0xff101422;
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        configureSystemBars();
        FrameLayout root=new FrameLayout(this);
        root.setBackgroundColor(SYSTEM_BAR_COLOR);
        root.setOnApplyWindowInsetsListener((v,insets)->{v.setPadding(insets.getSystemWindowInsetLeft(),insets.getSystemWindowInsetTop(),insets.getSystemWindowInsetRight(),insets.getSystemWindowInsetBottom());return insets;});
        web=new WebView(this);
        web.setBackgroundColor(0xffffffff);
        root.addView(web,new FrameLayout.LayoutParams(-1,-1));setContentView(root);
        WebSettings settings=web.getSettings();
        settings.setJavaScriptEnabled(true);settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);settings.setAllowContentAccess(true);
        settings.setAllowFileAccessFromFileURLs(false);settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setSupportMultipleWindows(false);
        if(android.os.Build.VERSION.SDK_INT>=26)settings.setSafeBrowsingEnabled(true);
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView view,WebResourceRequest request){return !isLocal(request.getUrl());}
            @Override public WebResourceResponse shouldInterceptRequest(WebView view,WebResourceRequest request){
                Uri uri=request.getUrl();
                if(!isLocal(uri))return denied();
                String asset=uri.getPath();if(asset==null)return denied();
                if(asset.equals("/"))asset="/index.html";
                if(asset.contains("..")||asset.contains("\\")||asset.contains("\0"))return denied();
                try{
                    if(asset.endsWith(".mp4"))return mediaResponse(asset,request);
                    return new WebResourceResponse(mime(asset),"UTF-8",getAssets().open("web"+asset));
                }
                catch(Exception error){return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",null,new ByteArrayInputStream("Fișier inexistent".getBytes(StandardCharsets.UTF_8)));}
            }
        });
        web.setWebChromeClient(new WebChromeClient(){
            @Override public boolean onShowFileChooser(WebView view,ValueCallback<Uri[]> callback,FileChooserParams params){
                if(chooser!=null)chooser.onReceiveValue(null);chooser=callback;
                Intent intent=new Intent(Intent.ACTION_OPEN_DOCUMENT);intent.addCategory(Intent.CATEGORY_OPENABLE);intent.setType("*/*");
                try{startActivityForResult(intent,IMPORT);}catch(ActivityNotFoundException error){chooser.onReceiveValue(null);chooser=null;notice("Nu este disponibil un selector de fișiere.");}return true;
            }
        });
        web.addJavascriptInterface(new BackupBridge(),"GetFitAndroid");
        web.loadUrl(ORIGIN+"/index.html");
    }
    private boolean isLocal(Uri uri){return "https".equals(uri.getScheme())&&"appassets.androidplatform.net".equals(uri.getHost());}
    private WebResourceResponse mediaResponse(String asset,WebResourceRequest request) throws Exception {
        AssetFileDescriptor descriptor=getAssets().openFd("web"+asset);
        long size=descriptor.getLength();
        String header=null;
        for(Map.Entry<String,String> entry:request.getRequestHeaders().entrySet())
            if("Range".equalsIgnoreCase(entry.getKey()))header=entry.getValue();
        MediaRange range=MediaRange.parse(header,size);
        Map<String,String> headers=new HashMap<>();
        headers.put("Accept-Ranges","bytes");headers.put("Content-Length",Long.toString(range.length));
        if(range.status==416) {
            descriptor.close();headers.put("Content-Range","bytes */"+size);
            return new WebResourceResponse("video/mp4",null,416,"Range Not Satisfiable",headers,new ByteArrayInputStream(new byte[0]));
        }
        if(range.status==206)headers.put("Content-Range","bytes "+range.start+"-"+range.end+"/"+size);
        InputStream input;
        try{input=range.stream(descriptor.createInputStream());}
        catch(Exception error){descriptor.close();throw error;}
        if("HEAD".equals(request.getMethod())){input.close();input=new ByteArrayInputStream(new byte[0]);}
        return new WebResourceResponse("video/mp4",null,range.status,range.status==206?"Partial Content":"OK",headers,input);
    }
    private static WebResourceResponse denied(){return new WebResourceResponse("text/plain","UTF-8",403,"Forbidden",null,new ByteArrayInputStream(new byte[0]));}
    private static String mime(String path){String p=path.toLowerCase(Locale.ROOT);if(p.endsWith(".html"))return "text/html";if(p.endsWith(".js")||p.endsWith(".mjs"))return "text/javascript";if(p.endsWith(".css"))return "text/css";if(p.endsWith(".json"))return "application/json";if(p.endsWith(".wasm"))return "application/wasm";if(p.endsWith(".jpg"))return "image/jpeg";if(p.endsWith(".svg"))return "image/svg+xml";if(p.endsWith(".png"))return "image/png";if(p.endsWith(".webp"))return "image/webp";return "application/octet-stream";}
    private void notice(String text){runOnUiThread(()->new AlertDialog.Builder(this).setMessage(text).setPositiveButton("Închide",null).show());}
    private final class BackupBridge{
        @JavascriptInterface public void exportBackup(String name,String text){
            if(text==null||text.length()>20000000||!text.contains("getfit-encrypted-profile")){notice("Copia nu este validă.");return;}
            runOnUiThread(()->{backup=text;Intent intent=new Intent(Intent.ACTION_CREATE_DOCUMENT);intent.addCategory(Intent.CATEGORY_OPENABLE);intent.setType("application/json");intent.putExtra(Intent.EXTRA_TITLE,name.replaceAll("[^\\p{L}\\p{N}._-]","_"));try{startActivityForResult(intent,EXPORT);}catch(ActivityNotFoundException error){backup=null;notice("Nu este disponibil un selector de fișiere.");}});
        }
    }
    @Override protected void onActivityResult(int request,int result,Intent data){super.onActivityResult(request,result,data);
        if(request==IMPORT&&chooser!=null){chooser.onReceiveValue(result==RESULT_OK&&data!=null?new Uri[]{data.getData()}:null);chooser=null;}
        if(request==EXPORT){if(result==RESULT_OK&&data!=null&&backup!=null){try(OutputStream output=getContentResolver().openOutputStream(data.getData())){output.write(backup.getBytes(StandardCharsets.UTF_8));notice("Copia de siguranță a fost salvată.");}catch(Exception error){notice("Nu am putut salva copia. Încearcă alt folder.");}}backup=null;}
    }
    private void configureSystemBars(){
        getWindow().setStatusBarColor(SYSTEM_BAR_COLOR);
        getWindow().setNavigationBarColor(SYSTEM_BAR_COLOR);
        View decor=getWindow().getDecorView();
        decor.setSystemUiVisibility(decor.getSystemUiVisibility() & ~(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR));
        if(Build.VERSION.SDK_INT>=29){getWindow().setNavigationBarContrastEnforced(false);getWindow().setStatusBarContrastEnforced(false);}
        if(Build.VERSION.SDK_INT>=30){WindowInsetsController controller=getWindow().getInsetsController();if(controller!=null)controller.setSystemBarsAppearance(0,WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS|WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS);}
    }
    @Override protected void onResume(){super.onResume();configureSystemBars();}
    private void navigateBack(){if(web.canGoBack())web.goBack();else super.onBackPressed();}
    @Override public void onBackPressed(){web.evaluateJavascript("Boolean(window.GetFitNavigation && window.GetFitNavigation.closeIfOpen())",value->{if(!"true".equals(value))navigateBack();});}
    @Override protected void onDestroy(){if(chooser!=null)chooser.onReceiveValue(null);web.removeJavascriptInterface("GetFitAndroid");web.destroy();super.onDestroy();}
}

"""Native WebView2 window, never opens a browser app/profile on Windows."""
def run_native(url, app):
    try:
        import webview
    except ImportError:
        raise RuntimeError('Thiếu pywebview. Chạy INSTALL_OPTIONAL.bat hoặc BUILD_INSTALLER.bat; cần Microsoft Edge WebView2 Runtime.') from None
    class WindowActions:
        def minimize(self):
            window.minimize()
        def maximize(self):
            if getattr(self, 'maxed', False):
                window.restore()
                self.maxed = False
            else:
                window.maximize()
                self.maxed = True
        def close(self):
        # UI confirms; if running, user can minimize instead of terminating.
            if app.current or app.proc:
                return False
            window.destroy()
            return True
    window = webview.create_window('AI Dev Studio', url, js_api=WindowActions(), width=1450, height=920, min_size=(850, 580), frameless=True, easy_drag=False, text_select=True, background_color='#11101d')

    def closing():
        if app.current or app.proc:
            window.minimize()
            return False
        return True
    window.events.closing += closing

    def watch():
        app.closed.wait()
        try:
            window.destroy()
        except Exception:
            pass
    webview.start(watch, gui='edgechromium', debug=False, private_mode=True)

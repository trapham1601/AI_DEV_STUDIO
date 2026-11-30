# Dev Studio Companion 5.4 (Android)
Ứng dụng Android Java/WebView riêng cho AI Dev Studio. Cần desktop 5.4 đang chạy, Tailscale trong mạng riêng và URL HTTPS *.ts.net từ Tailscale Serve. Không hỗ trợ HTTP công khai hoặc URL tùy ý. Nhập mã ghép nối sau khi mở. Quyền gửi nhiệm vụ được cấp ở máy tính. Không tự chạy cloud hoặc Git push. Không lưu mã ghép nối lâu dài.

Mở thư mục này trong Android Studio, dùng JDK 17, SDK 35, Gradle 8.9. Đồng bộ Gradle rồi chọn Build APK(s). File debug `app/build/outputs/apk/debug/app-debug.apk`. Hoặc chạy `BUILD_ANDROID.bat` ở thư mục cha nếu đã cấu hình Gradle và SDK.

Chưa biên dịch APK trong môi trường tạo mã nguồn vì thiếu Android SDK/Gradle và không thể tải công cụ. Không phải APK đã kiểm thử. Phiên bản phân phối cần ký release riêng.

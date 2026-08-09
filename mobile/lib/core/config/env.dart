import 'dart:io';

/// Where the app finds the API.
///
/// Overridable at build time so one codebase serves a simulator, a physical
/// handset on the office wifi, and the store build:
///
///   flutter run --dart-define=API_BASE_URL=http://192.168.1.20:8000
///   flutter build apk --dart-define=API_BASE_URL=https://ai-cargo.vercel.app
class Env {
  const Env._();

  static const String _override = String.fromEnvironment('API_BASE_URL');

  /// Production host, used when nothing is passed at build time.
  static const String _production = 'https://ai-cargo-gz52.vercel.app';

  /// The base URL for this build.
  ///
  /// The Android emulator reaches the host machine on 10.0.2.2, not localhost —
  /// localhost inside the emulator is the emulated device itself, and the
  /// resulting "connection refused" is the single most common first-run
  /// confusion when developing against a local backend.
  static String get apiBaseUrl {
    if (_override.isNotEmpty) return _override;
    if (kDebugBackend) {
      return Platform.isAndroid ? 'http://10.0.2.2:8000' : 'http://localhost:8000';
    }
    return _production;
  }

  /// Point at a locally running backend. Off by default so a release build
  /// cannot accidentally ship talking to a laptop.
  static const bool kDebugBackend =
      bool.fromEnvironment('USE_LOCAL_BACKEND', defaultValue: false);

  static String get apiV1 => '$apiBaseUrl/api/v1';

  /// Uploads are proxied through the API and can be slow on a 3G connection in
  /// a truck cab, so they get their own, longer budget.
  static const Duration connectTimeout = Duration(seconds: 15);
  static const Duration receiveTimeout = Duration(seconds: 30);
  static const Duration uploadTimeout = Duration(seconds: 90);
}

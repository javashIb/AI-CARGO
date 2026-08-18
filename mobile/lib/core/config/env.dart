import 'dart:io';

/// Where the app finds the API.
///
/// Supplied at build time, never guessed:
///
///   flutter build appbundle --release \
///     --dart-define=API_BASE_URL=https://api.your-domain.uz
///
///   flutter run --dart-define=USE_LOCAL_BACKEND=true
class Env {
  const Env._();

  /// The one production input. Everything else is a development convenience.
  static const String _override = String.fromEnvironment('API_BASE_URL');

  /// Point at a locally running backend. Off by default so a release build
  /// cannot accidentally ship talking to a laptop.
  static const bool kDebugBackend =
      bool.fromEnvironment('USE_LOCAL_BACKEND', defaultValue: false);

  /// True when this build knows where its API lives.
  static bool get isConfigured => _override.isNotEmpty || kDebugBackend;

  /// The base URL for this build.
  ///
  /// There is deliberately no production default. A hardcoded host was worse
  /// than no host: it pointed at whichever preview deployment happened to be
  /// live when it was written, so a release built without the flag shipped
  /// silently talking to a stranger's URL — and the failure surfaced as
  /// "nothing loads" long after the build left the machine.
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
    throw StateError(
      'No API_BASE_URL was compiled into this build. A release must be built '
      'with the API it talks to:\n'
      '  flutter build appbundle --release '
      '--dart-define=API_BASE_URL=https://api.your-domain.uz\n'
      'For a local backend instead: --dart-define=USE_LOCAL_BACKEND=true',
    );
  }

  static String get apiV1 => '$apiBaseUrl/api/v1';

  /// Uploads are proxied through the API and can be slow on a 3G connection in
  /// a truck cab, so they get their own, longer budget.
  static const Duration connectTimeout = Duration(seconds: 15);
  static const Duration receiveTimeout = Duration(seconds: 30);
  static const Duration uploadTimeout = Duration(seconds: 90);
}

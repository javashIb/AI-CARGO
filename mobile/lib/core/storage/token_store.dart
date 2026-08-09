import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Where credentials live.
///
/// Tokens go in the Keychain / EncryptedSharedPreferences, never in
/// SharedPreferences: the refresh token is valid for thirty days, and on a
/// rooted or jailbroken handset plain preferences are readable by any app.
///
/// Non-secret preferences — the chosen language, whether onboarding has been
/// seen — go in SharedPreferences, because they must be readable before the
/// first frame and the Keychain is comparatively slow.
class TokenStore {
  TokenStore({FlutterSecureStorage? storage})
      : _secure = storage ??
            const FlutterSecureStorage(
              aOptions: AndroidOptions(encryptedSharedPreferences: true),
              iOptions: IOSOptions(accessibility: KeychainAccessibility.first_unlock),
            );

  final FlutterSecureStorage _secure;

  static const _accessKey = 'access_token';
  static const _refreshKey = 'refresh_token';
  static const _localeKey = 'locale';
  static const _onboardedKey = 'onboarded';
  static const _roleKey = 'preferred_role';

  Future<String?> readAccessToken() => _secure.read(key: _accessKey);
  Future<String?> readRefreshToken() => _secure.read(key: _refreshKey);

  Future<void> saveTokens({
    required String accessToken,
    required String refreshToken,
  }) async {
    await _secure.write(key: _accessKey, value: accessToken);
    await _secure.write(key: _refreshKey, value: refreshToken);
  }

  /// Wipe credentials on sign-out.
  ///
  /// Only the token keys are deleted, not the whole store: the chosen language
  /// should survive signing out, or the app reverts to device language and the
  /// user has to pick again every time.
  Future<void> clearTokens() async {
    await _secure.delete(key: _accessKey);
    await _secure.delete(key: _refreshKey);
  }

  Future<String?> readLocale() async =>
      (await SharedPreferences.getInstance()).getString(_localeKey);

  Future<void> saveLocale(String code) async =>
      (await SharedPreferences.getInstance()).setString(_localeKey, code);

  Future<bool> hasOnboarded() async =>
      (await SharedPreferences.getInstance()).getBool(_onboardedKey) ?? false;

  Future<void> setOnboarded() async =>
      (await SharedPreferences.getInstance()).setBool(_onboardedKey, true);

  /// Which experience the user picked on the way in. A person may hold several
  /// roles; this is the one whose dashboard they want to land on.
  Future<String?> readPreferredRole() async =>
      (await SharedPreferences.getInstance()).getString(_roleKey);

  Future<void> savePreferredRole(String role) async =>
      (await SharedPreferences.getInstance()).setString(_roleKey, role);
}

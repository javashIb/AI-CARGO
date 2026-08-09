import 'dart:async';

import 'package:dio/dio.dart';

import '../config/env.dart';
import '../storage/token_store.dart';
import 'api_exception.dart';

/// The HTTP client every repository goes through.
///
/// Access tokens last fifteen minutes, which is far shorter than a session
/// spent scrolling loads in a truck cab. Rather than making every screen handle
/// a 401, the interceptor refreshes once and replays the original request, so a
/// token expiring mid-scroll is invisible.
class ApiClient {
  // ignore: prefer_initializing_formals
  // `tokens` is the public parameter name; the field behind it is private, and
  // `this._tokens` would leak the underscore into every call site.
  ApiClient({required TokenStore tokens, Dio? dio})
      : _tokens = tokens,
        _dio = dio ?? Dio() {
    _dio.options
      ..baseUrl = Env.apiV1
      ..connectTimeout = Env.connectTimeout
      ..receiveTimeout = Env.receiveTimeout
      ..headers['Accept'] = 'application/json'
      // Anything 4xx is a normal answer to be inspected, not a transport
      // failure; letting Dio throw on them would lose the error envelope.
      ..validateStatus = (status) => status != null && status < 500;

    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          if (options.extra['skipAuth'] != true) {
            final token = await _tokens.readAccessToken();
            if (token != null) {
              options.headers['Authorization'] = 'Bearer $token';
            }
          }
          handler.next(options);
        },
      ),
    );
  }

  final Dio _dio;
  final TokenStore _tokens;

  /// Set by the auth layer so an unrecoverable 401 can drop the user to login.
  void Function()? onSessionExpired;

  /// In-flight refresh, shared by every request that hits a 401 at once.
  ///
  /// Without this, a screen firing four parallel requests on a stale token
  /// starts four refreshes; three of them present an already-rotated refresh
  /// token and fail, and the user is signed out for no reason.
  Future<bool>? _refreshing;

  Dio get raw => _dio;

  /// Exposed so the auth repository can persist the token pair it receives.
  TokenStore get tokens => _tokens;

  Future<T> get<T>(
    String path, {
    Map<String, dynamic>? query,
    bool authenticated = true,
  }) =>
      _send<T>(() => _dio.get<dynamic>(
            path,
            queryParameters: _clean(query),
            options: Options(extra: {'skipAuth': !authenticated}),
          ));

  Future<T> post<T>(
    String path, {
    Object? body,
    Map<String, dynamic>? query,
    bool authenticated = true,
  }) =>
      _send<T>(() => _dio.post<dynamic>(
            path,
            data: body,
            queryParameters: _clean(query),
            options: Options(extra: {'skipAuth': !authenticated}),
          ));

  Future<T> patch<T>(String path, {Object? body}) =>
      _send<T>(() => _dio.patch<dynamic>(path, data: body));

  Future<T> delete<T>(String path) =>
      _send<T>(() => _dio.delete<dynamic>(path));

  /// Multipart upload with its own timeout — a document photo on a rural
  /// connection needs far longer than a JSON call.
  Future<T> upload<T>(String path, FormData form) => _send<T>(
        () => _dio.post<dynamic>(
          path,
          data: form,
          options: Options(sendTimeout: Env.uploadTimeout, receiveTimeout: Env.uploadTimeout),
        ),
      );

  Future<T> _send<T>(Future<Response<dynamic>> Function() call) async {
    try {
      var response = await call();

      if (response.statusCode == 401 && await _refreshTokens()) {
        response = await call();
      }

      if (response.statusCode != null && response.statusCode! >= 400) {
        throw ApiException.from(
          DioException(
            requestOptions: response.requestOptions,
            response: response,
            type: DioExceptionType.badResponse,
          ),
        );
      }
      return response.data as T;
    } on DioException catch (error) {
      throw ApiException.from(error);
    }
  }

  /// Exchange the refresh token for a new pair. Returns whether it worked.
  Future<bool> _refreshTokens() {
    return _refreshing ??= _doRefresh().whenComplete(() => _refreshing = null);
  }

  Future<bool> _doRefresh() async {
    final refresh = await _tokens.readRefreshToken();
    if (refresh == null) return false;

    try {
      // A bare Dio: going through `_dio` would re-enter this interceptor and,
      // if the refresh itself 401s, recurse.
      final response = await Dio(BaseOptions(baseUrl: Env.apiV1)).post<dynamic>(
        '/auth/refresh',
        data: {'refresh_token': refresh},
      );
      final data = response.data;
      if (data is Map && data['access_token'] != null) {
        await _tokens.saveTokens(
          accessToken: data['access_token'] as String,
          refreshToken: (data['refresh_token'] ?? refresh) as String,
        );
        return true;
      }
    } on DioException {
      // Fall through: the refresh token is dead too.
    }

    await _tokens.clearTokens();
    onSessionExpired?.call();
    return false;
  }

  /// Drop null values — Dio would otherwise serialise them as empty query
  /// parameters, and the backend treats `?city=` as a filter on the empty
  /// string rather than as no filter at all.
  Map<String, dynamic>? _clean(Map<String, dynamic>? query) {
    if (query == null) return null;
    final cleaned = <String, dynamic>{};
    query.forEach((key, value) {
      if (value != null && value != '') cleaned[key] = value;
    });
    return cleaned.isEmpty ? null : cleaned;
  }
}

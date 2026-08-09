import 'package:dio/dio.dart';
import 'package:flutter/widgets.dart';

import '../../l10n/app_localizations.dart';

/// A failure from the API, carrying the backend's stable error code.
///
/// Every backend failure arrives in one envelope:
///
///   {"error": {"code": "LOAD_NOT_FOUND", "message": "...", "field": null}}
///
/// The message is written in Uzbek — the backend is deliberately not
/// localised, because translating on the *code* here means the app can also
/// phrase errors it produces itself (no network, timeout) in the same voice,
/// and can do it without a round trip. `message` is the fallback for codes this
/// app has not been taught yet, which is better than showing nothing.
class ApiException implements Exception {
  const ApiException({
    required this.code,
    required this.message,
    this.field,
    this.statusCode,
  });

  final String code;
  final String message;

  /// Which form field the error belongs to, when the backend says.
  final String? field;
  final int? statusCode;

  /// True when retrying might plausibly work. Drives whether a screen offers a
  /// retry button or explains what the user has to change.
  bool get isRetryable =>
      code == 'NETWORK_ERROR' ||
      code == 'TIMEOUT' ||
      (statusCode != null && statusCode! >= 500);

  /// True when the session is gone and the user has to sign in again.
  bool get isUnauthenticated =>
      statusCode == 401 || code == 'NOT_AUTHENTICATED' || code == 'TOKEN_EXPIRED';

  /// A message in the user's language.
  String localized(BuildContext context) {
    final l = L.of(context);
    return switch (code) {
      'NETWORK_ERROR' => l.errorNetwork,
      'TIMEOUT' => l.errorTimeout,
      'INTERNAL_ERROR' || 'BAD_GATEWAY' => l.errorServer,
      'TELEGRAM_UNREACHABLE' => l.loginNoTelegram,
      'INVALID_PHONE' => l.loginInvalidPhone,
      'DRIVER_NOT_VERIFIED' => l.loadNeedsVerification,
      'UPLOAD_REJECTED' => l.docTooLarge,
      // Codes without a translation fall back to the server's own wording,
      // which is at least accurate and specific.
      _ => message.isNotEmpty ? message : l.errorGeneric,
    };
  }

  /// Build from whatever Dio produced — envelope, HTML, or no response at all.
  factory ApiException.from(DioException error) {
    if (error.type == DioExceptionType.connectionTimeout ||
        error.type == DioExceptionType.receiveTimeout ||
        error.type == DioExceptionType.sendTimeout) {
      return const ApiException(code: 'TIMEOUT', message: '');
    }
    if (error.type == DioExceptionType.connectionError ||
        error.type == DioExceptionType.unknown) {
      return const ApiException(code: 'NETWORK_ERROR', message: '');
    }

    final response = error.response;
    final data = response?.data;

    // Not every failure is the envelope. A crashed worker or a proxy returns
    // HTML, and blindly reading data['error'] throws a TypeError that buries
    // the status code — turning a diagnosable 503 into "something went wrong".
    if (data is Map && data['error'] is Map) {
      final body = data['error'] as Map;
      return ApiException(
        code: (body['code'] ?? 'UNKNOWN').toString(),
        message: (body['message'] ?? '').toString(),
        field: body['field']?.toString(),
        statusCode: response?.statusCode,
      );
    }

    return ApiException(
      code: 'HTTP_${response?.statusCode ?? 0}',
      message: '',
      statusCode: response?.statusCode,
    );
  }

  @override
  String toString() => 'ApiException($code, $statusCode): $message';
}

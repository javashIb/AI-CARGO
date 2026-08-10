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
  ///
  /// Every code the API can return to this app is mapped. The fallback exists
  /// for codes added server-side later, but it is a last resort: the server
  /// writes its messages in Uzbek, so falling through used to put "Kod
  /// noto'g'ri" in front of a user reading the app in English or Russian.
  String localized(BuildContext context) {
    final l = L.of(context);
    return switch (code) {
      'NETWORK_ERROR' => l.errorNetwork,
      'TIMEOUT' => l.errorTimeout,
      'INTERNAL_ERROR' || 'BAD_GATEWAY' => l.errorServer,
      'TELEGRAM_UNREACHABLE' => l.loginNoTelegram,
      'INVALID_PHONE' => l.loginInvalidPhone,
      'UPLOAD_REJECTED' => l.docTooLarge,

      // Signing in.
      'OTP_INVALID' => l.errorOtpInvalid,
      'OTP_NOT_FOUND' => l.errorOtpExpired,
      'OTP_ATTEMPTS_EXCEEDED' => l.errorOtpAttempts,
      'OTP_RATE_LIMITED' => l.errorOtpRateLimited,
      'NOT_AUTHENTICATED' ||
      'TOKEN_EXPIRED' ||
      'TOKEN_INVALID' ||
      'TOKEN_WRONG_TYPE' ||
      'NO_REFRESH_TOKEN' =>
        l.errorSessionExpired,
      'ACCOUNT_INACTIVE' => l.errorAccountInactive,
      'INSUFFICIENT_ROLE' || 'ADMIN_ONLY' => l.errorForbidden,

      // Reaching for something that is gone, or was never yours.
      'LOAD_NOT_FOUND' ||
      'VEHICLE_NOT_FOUND' ||
      'LISTING_NOT_FOUND' ||
      'TRIP_NOT_FOUND' ||
      'BID_NOT_FOUND' ||
      'DOCUMENT_NOT_FOUND' ||
      'NOTIFICATION_NOT_FOUND' ||
      'MATCH_NOT_FOUND' ||
      'USER_NOT_FOUND' ||
      'TRADE_REQUEST_NOT_FOUND' =>
        l.errorNotFound,
      'NOT_LOAD_OWNER' ||
      'NOT_VEHICLE_OWNER' ||
      'NOT_LISTING_OWNER' ||
      'NOT_TRIP_PARTICIPANT' ||
      'NOT_DOCUMENT_OWNER' =>
        l.errorNotYours,

      // The marketplace moved on while this screen was open.
      'LOAD_NOT_OPEN' => l.errorLoadNotOpen,
      'BID_NOT_PENDING' => l.errorBidNotPending,
      'INVALID_TRIP_TRANSITION' => l.errorTripTransition,
      'REQUEST_NOT_ACTIVE' || 'QUOTE_NOT_AVAILABLE' => l.errorNotFound,

      // Verification.
      'DRIVER_NOT_VERIFIED' || 'VEHICLE_NOT_VERIFIED' => l.loadNeedsVerification,
      'DOCUMENTS_INCOMPLETE' => l.errorDocumentsIncomplete,
      'ALREADY_SUBMITTED' || 'VERIFICATION_IN_REVIEW' => l.errorAlreadySubmitted,
      'DOCUMENT_LOCKED' => l.errorDocumentLocked,
      'REASON_REQUIRED' => l.errorReasonRequired,

      // Form input the server rejected.
      'BUDGET_RANGE_INVALID' => l.errorBudgetRange,
      'CAPACITY_EXCEEDS_VEHICLE' => l.errorCapacityExceeds,
      'WINDOW_IN_PAST' => l.errorWindowInPast,
      'FX_RATE_MISSING' => l.errorFxMissing,
      'STORAGE_UNAVAILABLE' || 'STORAGE_NOT_CONFIGURED' =>
        l.errorStorageUnavailable,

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

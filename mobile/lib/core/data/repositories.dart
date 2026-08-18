import 'dart:io';

import 'package:dio/dio.dart';

import '../models/models.dart';
import '../network/api_client.dart';

/// Thin wrappers over the API.
///
/// Deliberately thin: these translate JSON into models and nothing else. Any
/// rule that decides *what may happen* — whether a driver may bid, whether a
/// document may be replaced — lives on the server, where it cannot be bypassed
/// by an old build of the app.

class AuthRepository {
  AuthRepository(this._api);
  final ApiClient _api;

  /// Ask for a verification code. The response says how it was delivered, and
  /// in demo mode carries the code itself.
  Future<OtpChallenge> requestCode(String phone) async {
    final json = await _api.post<Map<String, dynamic>>(
      '/auth/otp/request',
      body: {'phone': phone},
      authenticated: false,
    );
    return OtpChallenge(
      phone: json['phone']?.toString() ?? phone,
      expiresIn: (json['expires_in'] as num?)?.toInt() ?? 300,
      demoMode: json['demo_mode'] == true,
      demoCode: json['code']?.toString(),
      channel: json['channel']?.toString() ?? 'TELEGRAM',
    );
  }

  /// Redeem a code. [role] is the side of the marketplace chosen during
  /// onboarding; the server applies it only when this call creates the account,
  /// so signing in again never rewrites an existing user's roles.
  Future<AppUser> verifyCode(String phone, String code, {String? role}) async {
    final json = await _api.post<Map<String, dynamic>>(
      '/auth/otp/verify',
      body: {
        'phone': phone,
        'code': code,
        if (role != null && role != 'GUEST') 'role': role,
      },
      authenticated: false,
    );
    await _persist(json);
    return AppUser.fromJson((json['user'] as Map).cast<String, dynamic>());
  }

  /// Sign in as a seeded persona. Present so the product can be demonstrated
  /// without a phone; the endpoint only exists while DEMO_MODE is on.
  Future<AppUser> demoSignIn(String phone) async {
    final json = await _api.post<Map<String, dynamic>>(
      '/auth/demo',
      body: {'phone': phone},
      authenticated: false,
    );
    await _persist(json);
    return AppUser.fromJson((json['user'] as Map).cast<String, dynamic>());
  }

  Future<AppUser> me() async {
    final json = await _api.get<Map<String, dynamic>>('/me');
    return AppUser.fromJson(json);
  }

  Future<AppUser> updateProfile(Map<String, dynamic> changes) async {
    final json = await _api.patch<Map<String, dynamic>>('/me', body: changes);
    return AppUser.fromJson(json);
  }

  Future<Map<String, double>> fxRates() async {
    final json = await _api.get<Map<String, dynamic>>('/fx-rates', authenticated: false);
    return ((json['rates'] as Map?) ?? {})
        .map((k, v) => MapEntry(k.toString(), (v as num).toDouble()));
  }

  Future<void> _persist(Map<String, dynamic> json) async {
    await _api.tokens.saveTokens(
      accessToken: json['access_token'] as String,
      refreshToken: json['refresh_token'] as String,
    );
  }
}

class OtpChallenge {
  const OtpChallenge({
    required this.phone,
    required this.expiresIn,
    required this.demoMode,
    required this.channel,
    this.demoCode,
  });

  final String phone;
  final int expiresIn;
  final bool demoMode;
  final String channel;
  final String? demoCode;
}

/// Search parameters for the cargo list. A value object rather than a dozen
/// arguments, so the filter sheet can hold one of these and the list can
/// rebuild from it.
class LoadQuery {
  const LoadQuery({
    this.status = 'OPEN',
    this.q,
    this.pickupCity,
    this.dropoffCity,
    this.minBudgetUzs,
    this.maxWeightKg,
    this.vType,
    this.sort = 'newest',
    this.mine = false,
    this.limit = 50,
  });

  final String? status;
  final String? q;
  final String? pickupCity;
  final String? dropoffCity;
  final int? minBudgetUzs;
  final int? maxWeightKg;
  final String? vType;
  final String sort;
  final bool mine;
  final int limit;

  LoadQuery copyWith({
    String? status,
    String? q,
    String? pickupCity,
    String? dropoffCity,
    int? minBudgetUzs,
    int? maxWeightKg,
    String? vType,
    String? sort,
    bool? mine,
    bool clearFilters = false,
  }) {
    if (clearFilters) return LoadQuery(status: status ?? this.status, mine: mine ?? this.mine);
    return LoadQuery(
      status: status ?? this.status,
      q: q ?? this.q,
      pickupCity: pickupCity ?? this.pickupCity,
      dropoffCity: dropoffCity ?? this.dropoffCity,
      minBudgetUzs: minBudgetUzs ?? this.minBudgetUzs,
      maxWeightKg: maxWeightKg ?? this.maxWeightKg,
      vType: vType ?? this.vType,
      sort: sort ?? this.sort,
      mine: mine ?? this.mine,
      limit: limit,
    );
  }

  /// How many filters beyond the defaults are active — drives the badge on the
  /// filter button, so the user can tell why a list looks short.
  int get activeCount => [
        q,
        pickupCity,
        dropoffCity,
        minBudgetUzs,
        maxWeightKg,
        vType,
      ].where((v) => v != null && v != '').length;

  Map<String, dynamic> toQuery() => {
        'status': status,
        'q': q,
        'pickup_city': pickupCity,
        'dropoff_city': dropoffCity,
        'min_budget_uzs': minBudgetUzs,
        'max_weight_kg': maxWeightKg,
        'v_type': vType,
        'sort': sort,
        'mine': mine ? true : null,
        'limit': limit,
      };
}

class LoadsRepository {
  LoadsRepository(this._api);
  final ApiClient _api;

  /// Browsing works signed out — a guest evaluating the app should see a real
  /// market before being asked for a phone number.
  Future<List<CargoLoad>> search(LoadQuery query, {bool authenticated = true}) async {
    final json = await _api.get<Map<String, dynamic>>(
      '/loads',
      query: query.toQuery(),
      authenticated: authenticated,
    );
    return ((json['items'] as List?) ?? [])
        .map((e) => CargoLoad.fromJson((e as Map).cast<String, dynamic>()))
        .toList();
  }

  Future<CargoLoad> byId(String id, {bool authenticated = true}) async {
    final json = await _api.get<Map<String, dynamic>>('/loads/$id',
        authenticated: authenticated);
    return CargoLoad.fromJson(json);
  }

  Future<CargoLoad> create(Map<String, dynamic> body) async {
    final json = await _api.post<Map<String, dynamic>>('/loads', body: body);
    return CargoLoad.fromJson(json);
  }

  /// Offers on a load. The server restricts this to the shipper who posted it.
  Future<List<Bid>> bidsFor(String loadId) async {
    final json = await _api.get<Map<String, dynamic>>('/loads/$loadId/bids');
    return ((json['items'] as List?) ?? [])
        .map((e) => Bid.fromJson((e as Map).cast<String, dynamic>()))
        .toList();
  }

  /// Accept an offer. The server does this atomically — trip created, load
  /// MATCHED, vehicle EN_ROUTE, sibling bids rejected — so there is no partial
  /// state for the app to reconcile.
  /// Correct a load already posted. Partial: only what is sent is touched.
  Future<CargoLoad> update(String id, Map<String, dynamic> body) async {
    final json = await _api.patch<Map<String, dynamic>>('/loads/$id', body: body);
    return CargoLoad.fromJson(json);
  }

  /// Run the matching engine for a load and return the ranked result.
  ///
  /// POST rather than GET: this executes the engine and persists the ranking,
  /// which is what makes the numbers on screen reproducible afterwards.
  Future<MatchRun> findMatches(String loadId, {int topN = 10}) async {
    final json = await _api.post<Map<String, dynamic>>(
      '/loads/$loadId/match',
      query: {'top_n': topN},
    );
    return MatchRun.fromJson(json);
  }

  Future<void> acceptBid(String bidId) =>
      _api.post<dynamic>('/bids/$bidId/accept');

  /// Place a bid on someone else's load. The server refuses this unless the
  /// driver is verified — the app checks too, only to fail earlier and more
  /// helpfully.
  Future<void> bid({
    required String loadId,
    required String vehicleId,
    required int amountUzs,
    String? message,
  }) =>
      _api.post<dynamic>('/bids', body: {
        'load_id': loadId,
        'vehicle_id': vehicleId,
        'amount_uzs': amountUzs,
        if (message != null && message.isNotEmpty) 'message': message,
      });
}

class VehiclesRepository {
  VehiclesRepository(this._api);
  final ApiClient _api;

  Future<List<Vehicle>> mine() async {
    final json = await _api.get<Map<String, dynamic>>('/vehicles', query: {'mine': true});
    return ((json['items'] as List?) ?? [])
        .map((e) => Vehicle.fromJson((e as Map).cast<String, dynamic>()))
        .toList();
  }

  Future<Vehicle> create(Map<String, dynamic> body) async {
    final json = await _api.post<Map<String, dynamic>>('/vehicles', body: body);
    return Vehicle.fromJson(json);
  }
}

class DocumentsRepository {
  DocumentsRepository(this._api);
  final ApiClient _api;

  Future<List<UploadedDocument>> list({String? vehicleId}) async {
    final json = await _api.get<List<dynamic>>(
      '/documents',
      query: {'vehicle_id': vehicleId},
    );
    return json
        .map((e) => UploadedDocument.fromJson((e as Map).cast<String, dynamic>()))
        .toList();
  }

  /// Upload one file. The caller compresses first — a raw camera JPEG is
  /// several megabytes and the API proxies uploads through a serverless
  /// function with a request-body ceiling.
  Future<UploadedDocument> upload({
    required File file,
    required DocumentKind kind,
    String? vehicleId,
  }) async {
    final form = FormData.fromMap({
      'kind': kind.wire,
      if (vehicleId != null) 'vehicle_id': vehicleId,
      'file': await MultipartFile.fromFile(file.path),
    });
    final json = await _api.upload<Map<String, dynamic>>('/documents', form);
    return UploadedDocument.fromJson(json);
  }

  Future<void> delete(String id) => _api.delete<dynamic>('/documents/$id');
}

class VerificationRepository {
  VerificationRepository(this._api);
  final ApiClient _api;

  Future<VerificationOverview> overview() async {
    final json = await _api.get<Map<String, dynamic>>('/verification');
    return VerificationOverview.fromJson(json);
  }

  Future<void> submitDriver() => _api.post<dynamic>('/verification/submit');

  Future<void> submitVehicle(String vehicleId) =>
      _api.post<dynamic>('/vehicles/$vehicleId/verification/submit');
}

/// Search parameters for the truck market, mirroring LoadQuery.
class ListingQuery {
  const ListingQuery({
    this.q,
    this.originCity,
    this.destCity,
    this.vType,
    this.minCapacityKg,
    this.sort = 'soonest',
    this.mine = false,
  });

  final String? q;
  final String? originCity;
  final String? destCity;
  final String? vType;
  final int? minCapacityKg;
  final String sort;
  final bool mine;

  /// How many filters beyond the defaults are set — drives the badge, so a
  /// short list is explained rather than mysterious.
  int get activeCount => [q, originCity, destCity, vType, minCapacityKg]
      .where((v) => v != null && v != '')
      .length;

  ListingQuery copyWith({String? sort, bool? mine, String? q, bool clearQ = false}) =>
      ListingQuery(
        q: clearQ ? null : (q ?? this.q),
        originCity: originCity,
        destCity: destCity,
        vType: vType,
        minCapacityKg: minCapacityKg,
        sort: sort ?? this.sort,
        mine: mine ?? this.mine,
      );
}

class ListingsRepository {
  ListingsRepository(this._api);
  final ApiClient _api;

  Future<List<VehicleListing>> search({
    String? q,
    String? originCity,
    String? destCity,
    String? vType,
    int? minCapacityKg,
    String sort = 'soonest',
    bool mine = false,
    bool authenticated = true,
  }) async {
    final json = await _api.get<Map<String, dynamic>>(
      '/vehicle-listings',
      query: {
        'q': q,
        'origin_city': originCity,
        'dest_city': destCity,
        'v_type': vType,
        'min_capacity_kg': minCapacityKg,
        'sort': sort,
        'mine': mine ? true : null,
      },
      authenticated: authenticated,
    );
    return ((json['items'] as List?) ?? [])
        .map((e) => VehicleListing.fromJson((e as Map).cast<String, dynamic>()))
        .toList();
  }

  Future<VehicleListing> detail(String id, {bool authenticated = true}) async {
    final json = await _api.get<Map<String, dynamic>>(
      '/vehicle-listings/$id',
      authenticated: authenticated,
    );
    return VehicleListing.fromJson(json);
  }

  /// The truck behind a listing. Public, like the market itself — a shipper
  /// comparing offers needs the specs before deciding whom to call.
  Future<Vehicle> vehicle(String vehicleId, {bool authenticated = true}) async {
    final json = await _api.get<Map<String, dynamic>>(
      '/vehicles/$vehicleId',
      authenticated: authenticated,
    );
    return Vehicle.fromJson(json);
  }

  Future<VehicleListing> create(Map<String, dynamic> body) async {
    final json = await _api.post<Map<String, dynamic>>('/vehicle-listings', body: body);
    return VehicleListing.fromJson(json);
  }

  Future<void> cancel(String id) => _api.patch<dynamic>(
        '/vehicle-listings/$id',
        body: {'status': 'CANCELLED'},
      );
}

class TripsRepository {
  TripsRepository(this._api);
  final ApiClient _api;

  Future<List<Trip>> list({String scope = 'any', bool activeOnly = true}) async {
    final json = await _api.get<Map<String, dynamic>>(
      '/trips',
      query: {'scope': scope, 'active_only': activeOnly, 'limit': 100},
    );
    return ((json['items'] as List?) ?? [])
        .map((e) => Trip.fromJson((e as Map).cast<String, dynamic>()))
        .toList();
  }

  Future<Map<String, dynamic>> detail(String id) =>
      _api.get<Map<String, dynamic>>('/trips/$id');

  Future<void> advance(String id, String status) =>
      _api.post<dynamic>('/trips/$id/events', body: {'status': status});
}

class NotificationsRepository {
  NotificationsRepository(this._api);
  final ApiClient _api;

  Future<({List<AppNotification> items, int unread})> list() async {
    final json = await _api.get<Map<String, dynamic>>('/notifications');
    return (
      items: ((json['items'] as List?) ?? [])
          .map((e) => AppNotification.fromJson((e as Map).cast<String, dynamic>()))
          .toList(),
      unread: (json['unread_count'] as num?)?.toInt() ?? 0,
    );
  }

  Future<void> markRead(String id) => _api.post<dynamic>('/notifications/$id/read');

  Future<void> markAllRead() => _api.post<dynamic>('/notifications/read-all');

  /// Hand this installation's push token to the server.
  Future<void> registerDevice({required String token, required String platform, required String locale}) =>
      _api.post<dynamic>('/devices',
          body: {'token': token, 'platform': platform, 'locale': locale});

  Future<void> unregisterDevice(String token) => _api.delete<dynamic>('/devices/$token');
}

class AnalyticsRepository {
  AnalyticsRepository(this._api);
  final ApiClient _api;

  /// Headline figures, readable without an account — this is what a guest sees
  /// on the landing screen.
  Future<Map<String, dynamic>> public() =>
      _api.get<Map<String, dynamic>>('/analytics/public', authenticated: false);
}

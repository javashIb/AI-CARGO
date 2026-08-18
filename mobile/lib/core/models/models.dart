/// Domain models, mirroring the API payloads in CLAUDE.md §7.
///
/// Hand-written rather than generated: the app reads far fewer fields than the
/// backend sends, and a build_runner step for a dozen classes costs more than
/// it saves. Every parser is defensive about nulls, because a field the mobile
/// app has not been taught about yet must never crash a list.
library;

double _toDouble(Object? value) => switch (value) {
      final num n => n.toDouble(),
      final String s => double.tryParse(s) ?? 0,
      _ => 0,
    };

int _toInt(Object? value) => switch (value) {
      final num n => n.toInt(),
      final String s => int.tryParse(s) ?? 0,
      _ => 0,
    };

DateTime? _toDate(Object? value) =>
    value is String ? DateTime.tryParse(value)?.toLocal() : null;

/// A point on the map. The API uses {lat, lng}; note that PostGIS stores
/// POINT(x=lng y=lat), which the backend already accounts for.
class GeoPoint {
  const GeoPoint(this.lat, this.lng);

  final double lat;
  final double lng;

  static GeoPoint? tryParse(Object? json) {
    if (json is! Map) return null;
    final lat = json['lat'];
    final lng = json['lng'];
    if (lat == null || lng == null) return null;
    return GeoPoint(_toDouble(lat), _toDouble(lng));
  }

  Map<String, double> toJson() => {'lat': lat, 'lng': lng};
}

enum VerificationStatus {
  draft,
  pending,
  approved,
  rejected,
  suspended;

  static VerificationStatus parse(Object? value) => switch (value) {
        'APPROVED' => VerificationStatus.approved,
        'PENDING' => VerificationStatus.pending,
        'REJECTED' => VerificationStatus.rejected,
        'SUSPENDED' => VerificationStatus.suspended,
        _ => VerificationStatus.draft,
      };

  bool get canBid => this == VerificationStatus.approved;
}

class AppUser {
  const AppUser({
    required this.id,
    required this.phone,
    required this.fullName,
    required this.roles,
    required this.locale,
    required this.rating,
    required this.completedTrips,
    required this.verificationStatus,
    this.companyName,
    this.rejectionReason,
  });

  final String id;
  final String phone;
  final String fullName;
  final List<String> roles;
  final String locale;
  final double rating;
  final int completedTrips;
  final VerificationStatus verificationStatus;
  final String? companyName;
  final String? rejectionReason;

  bool hasRole(String role) => roles.contains(role);

  /// Which dashboard this account lands on when it holds several roles.
  ///
  /// Carrier wins over shipper because the driver view is the more specialised
  /// one — a dispatcher who also ships can switch, but a driver shown a shipper
  /// dashboard is simply lost. Mirrors `frontend/lib/roles.ts`.
  String get primaryRole {
    for (final role in const ['CARRIER', 'SHIPPER', 'LOGISTICIAN', 'BUYER', 'SELLER', 'ADMIN']) {
      if (roles.contains(role)) return role;
    }
    return 'SHIPPER';
  }

  factory AppUser.fromJson(Map<String, dynamic> json) => AppUser(
        id: json['id']?.toString() ?? '',
        phone: json['phone']?.toString() ?? '',
        fullName: json['full_name']?.toString() ?? '',
        roles: (json['roles'] as List?)?.map((e) => e.toString()).toList() ?? const [],
        locale: json['locale']?.toString() ?? 'uz',
        rating: _toDouble(json['rating']),
        completedTrips: _toInt(json['completed_trips']),
        verificationStatus: VerificationStatus.parse(json['verification_status']),
        companyName: json['company_name']?.toString(),
        rejectionReason: json['rejection_reason']?.toString(),
      );
}

/// How the shipper will pay. A filter drivers apply before deciding a job is
/// worth taking — cash on delivery and a transfer in thirty days are very
/// different propositions when you are financing your own fuel.
enum PaymentType {
  cash('CASH'),
  bankTransfer('BANK_TRANSFER'),
  card('CARD'),
  deferred('DEFERRED');

  const PaymentType(this.wire);
  final String wire;

  static PaymentType parse(Object? value) => PaymentType.values
      .firstWhere((p) => p.wire == value, orElse: () => PaymentType.cash);
}

class CargoLoad {
  const CargoLoad({
    required this.id,
    required this.title,
    required this.cargoType,
    required this.weightKg,
    required this.volumeM3,
    required this.pickupCity,
    required this.dropoffCity,
    required this.routeKm,
    required this.budgetMinUzs,
    required this.budgetMaxUzs,
    required this.status,
    this.pickup,
    this.dropoff,
    this.pickupFrom,
    this.pickupUntil,
    this.deliverBy,
    this.pickupAddress,
    this.dropoffAddress,
    this.shipperName,
    this.shipperId,
    this.matchCount = 0,
    this.currency = 'UZS',
    this.fxRateToUzs = 1,
    this.paymentType = PaymentType.cash,
    this.allowedVTypes = const [],
  });

  final String id;
  final String title;
  final String cargoType;
  final int weightKg;
  final double volumeM3;
  final String pickupCity;
  final String dropoffCity;
  final double routeKm;
  final int budgetMinUzs;
  final int budgetMaxUzs;
  final String status;
  final GeoPoint? pickup;
  final GeoPoint? dropoff;
  final DateTime? pickupFrom;
  final DateTime? pickupUntil;
  final DateTime? deliverBy;
  final String? pickupAddress;
  final String? dropoffAddress;
  final String? shipperName;
  final String? shipperId;
  final int matchCount;
  final String currency;
  final double fxRateToUzs;
  final PaymentType paymentType;

  /// Body types this cargo *requires*. Empty means any trailer will do — which
  /// is deliberately distinct from a vehicle's own `vType`.
  final List<String> allowedVTypes;

  /// The budget as the shipper entered it. Derived from the canonical so'm
  /// figure so the two can never drift apart.
  double get budgetMaxEntered =>
      currency == 'UZS' ? budgetMaxUzs.toDouble() : budgetMaxUzs / fxRateToUzs;
  double get budgetMinEntered =>
      currency == 'UZS' ? budgetMinUzs.toDouble() : budgetMinUzs / fxRateToUzs;

  factory CargoLoad.fromJson(Map<String, dynamic> json) => CargoLoad(
        id: json['id']?.toString() ?? '',
        title: json['title']?.toString() ?? '',
        cargoType: json['c_type']?.toString() ?? 'GENERAL',
        weightKg: _toInt(json['weight_kg']),
        volumeM3: _toDouble(json['volume_m3']),
        pickupCity: json['pickup_city']?.toString() ?? '',
        dropoffCity: json['dropoff_city']?.toString() ?? '',
        routeKm: _toDouble(json['route_km']),
        budgetMinUzs: _toInt(json['budget_min_uzs']),
        budgetMaxUzs: _toInt(json['budget_max_uzs']),
        status: json['status']?.toString() ?? 'OPEN',
        pickup: GeoPoint.tryParse(json['pickup']),
        dropoff: GeoPoint.tryParse(json['dropoff']),
        pickupFrom: _toDate(json['pickup_from']),
        pickupUntil: _toDate(json['pickup_until']),
        deliverBy: _toDate(json['deliver_by']),
        pickupAddress: json['pickup_address']?.toString(),
        dropoffAddress: json['dropoff_address']?.toString(),
        shipperName: json['shipper_name']?.toString(),
        shipperId: json['shipper_id']?.toString(),
        matchCount: _toInt(json['match_count']),
        currency: json['currency']?.toString() ?? 'UZS',
        fxRateToUzs: json['fx_rate_to_uzs'] == null
            ? 1
            : _toDouble(json['fx_rate_to_uzs']),
        paymentType: PaymentType.parse(json['payment_type']),
        allowedVTypes: (json['allowed_v_types'] as List?)
                ?.map((e) => e.toString())
                .toList() ??
            const [],
      );
}

/// A carrier's offer on a load, as the shipper sees it.
class Bid {
  const Bid({
    required this.id,
    required this.amountUzs,
    required this.status,
    required this.carrierName,
    required this.carrierRating,
    required this.plateNumber,
    required this.vType,
    this.capacityKg,
    this.makeModel,
    this.message,
    this.createdAt,
  });

  final String id;
  final int amountUzs;
  final String status;
  final String carrierName;
  final double carrierRating;
  final String plateNumber;
  final String vType;
  final int? capacityKg;
  final String? makeModel;
  final String? message;
  final DateTime? createdAt;

  bool get isPending => status == 'PENDING';

  factory Bid.fromJson(Map<String, dynamic> json) => Bid(
        id: json['id']?.toString() ?? '',
        amountUzs: _toInt(json['amount_uzs']),
        status: json['status']?.toString() ?? 'PENDING',
        carrierName: json['carrier_name']?.toString() ?? '',
        carrierRating: _toDouble(json['carrier_rating']),
        plateNumber: json['plate_number']?.toString() ?? '',
        vType: json['v_type']?.toString() ?? 'OTHER',
        capacityKg: json['capacity_kg'] == null ? null : _toInt(json['capacity_kg']),
        makeModel: json['make_model']?.toString(),
        message: json['message']?.toString(),
        createdAt: _toDate(json['created_at']),
      );
}

class Vehicle {
  const Vehicle({
    required this.id,
    required this.plateNumber,
    required this.vType,
    required this.capacityKg,
    required this.volumeM3,
    required this.status,
    required this.verificationStatus,
    this.make,
    this.model,
    this.productionYear,
    this.hasTrailer = false,
    this.trailerType,
    this.photoUrl,
    this.rejectionReason,
  });

  final String id;
  final String plateNumber;
  final String vType;
  final int capacityKg;
  final double volumeM3;
  final String status;
  final VerificationStatus verificationStatus;
  final String? make;
  final String? model;
  final int? productionYear;
  final bool hasTrailer;
  final String? trailerType;
  final String? photoUrl;
  final String? rejectionReason;

  String get displayName {
    final parts = [make, model].where((p) => p != null && p.isNotEmpty).join(' ');
    return parts.isEmpty ? plateNumber : parts;
  }

  /// One line for a truck picker. [displayName] falls back to the plate when a
  /// driver never filled in make and model, so joining the two unconditionally
  /// rendered "10 B 405 KR · 10 B 405 KR" for every seeded vehicle.
  String get pickerLabel =>
      displayName == plateNumber ? plateNumber : '$plateNumber · $displayName';

  factory Vehicle.fromJson(Map<String, dynamic> json) => Vehicle(
        id: json['id']?.toString() ?? '',
        plateNumber: json['plate_number']?.toString() ?? '',
        vType: json['v_type']?.toString() ?? 'OTHER',
        capacityKg: _toInt(json['capacity_kg']),
        volumeM3: _toDouble(json['volume_m3']),
        status: json['status']?.toString() ?? 'AVAILABLE',
        verificationStatus: VerificationStatus.parse(json['verification_status']),
        make: json['make']?.toString(),
        model: json['model']?.toString(),
        productionYear: json['production_year'] == null ? null : _toInt(json['production_year']),
        hasTrailer: json['has_trailer'] == true,
        trailerType: json['trailer_type']?.toString(),
        photoUrl: json['photo_url']?.toString(),
        rejectionReason: json['rejection_reason']?.toString(),
      );
}

class VehicleListing {
  const VehicleListing({
    required this.id,
    required this.vehicleId,
    required this.originCity,
    required this.availableFrom,
    required this.availableUntil,
    required this.freeCapacityKg,
    required this.freeVolumeM3,
    required this.status,
    required this.currency,
    this.destCity,
    this.origin,
    this.dest,
    this.pricePerKmUzs,
    this.pricePerKm,
    this.carrierName,
    this.carrierRating,
    this.plateNumber,
    this.vType,
    this.note,
  });

  final String id;
  final String vehicleId;
  final String originCity;
  final String? destCity;
  final GeoPoint? origin;
  final GeoPoint? dest;
  final DateTime? availableFrom;
  final DateTime? availableUntil;
  final int freeCapacityKg;
  final double freeVolumeM3;
  final int? pricePerKmUzs;
  final double? pricePerKm;
  final String currency;
  final String status;
  final String? carrierName;
  final double? carrierRating;
  final String? plateNumber;
  final String? vType;
  final String? note;

  factory VehicleListing.fromJson(Map<String, dynamic> json) => VehicleListing(
        id: json['id']?.toString() ?? '',
        vehicleId: json['vehicle_id']?.toString() ?? '',
        originCity: json['origin_city']?.toString() ?? '',
        destCity: json['dest_city']?.toString(),
        origin: GeoPoint.tryParse(json['origin']),
        dest: GeoPoint.tryParse(json['dest']),
        availableFrom: _toDate(json['available_from']),
        availableUntil: _toDate(json['available_until']),
        freeCapacityKg: _toInt(json['free_capacity_kg']),
        freeVolumeM3: _toDouble(json['free_volume_m3']),
        pricePerKmUzs: json['price_per_km_uzs'] == null ? null : _toInt(json['price_per_km_uzs']),
        pricePerKm: json['price_per_km'] == null ? null : _toDouble(json['price_per_km']),
        currency: json['currency']?.toString() ?? 'UZS',
        status: json['status']?.toString() ?? 'ACTIVE',
        carrierName: json['carrier_name']?.toString(),
        carrierRating: json['carrier_rating'] == null ? null : _toDouble(json['carrier_rating']),
        plateNumber: json['plate_number']?.toString(),
        vType: json['v_type']?.toString(),
        note: json['note']?.toString(),
      );
}

enum DocumentKind {
  vehiclePhoto('VEHICLE_PHOTO'),
  techPassportFront('TECH_PASSPORT_FRONT'),
  techPassportBack('TECH_PASSPORT_BACK'),
  driverLicense('DRIVER_LICENSE'),
  other('OTHER');

  const DocumentKind(this.wire);
  final String wire;

  static DocumentKind parse(Object? value) => DocumentKind.values
      .firstWhere((k) => k.wire == value, orElse: () => DocumentKind.other);
}

class UploadedDocument {
  const UploadedDocument({
    required this.id,
    required this.kind,
    required this.url,
    required this.contentType,
    this.vehicleId,
  });

  final String id;
  final DocumentKind kind;
  final String url;
  final String contentType;
  final String? vehicleId;

  factory UploadedDocument.fromJson(Map<String, dynamic> json) => UploadedDocument(
        id: json['id']?.toString() ?? '',
        kind: DocumentKind.parse(json['kind']),
        url: json['url']?.toString() ?? '',
        contentType: json['content_type']?.toString() ?? '',
        vehicleId: json['vehicle_id']?.toString(),
      );
}

/// One subject's standing in the verification queue, plus what is still needed
/// to move it forward — which is what lets the UI show progress rather than
/// only failing at submit time.
class VerificationState {
  const VerificationState({
    required this.status,
    required this.missingDocuments,
    required this.canSubmit,
    this.rejectionReason,
    this.vehicleId,
    this.plateNumber,
  });

  final VerificationStatus status;
  final List<DocumentKind> missingDocuments;
  final bool canSubmit;
  final String? rejectionReason;
  final String? vehicleId;
  final String? plateNumber;

  factory VerificationState.fromJson(Map<String, dynamic> json) => VerificationState(
        status: VerificationStatus.parse(json['status']),
        missingDocuments: (json['missing_documents'] as List? ?? [])
            .map(DocumentKind.parse)
            .toList(),
        canSubmit: json['can_submit'] == true,
        rejectionReason: json['rejection_reason']?.toString(),
        vehicleId: json['vehicle_id']?.toString(),
        plateNumber: json['plate_number']?.toString(),
      );
}

class VerificationOverview {
  const VerificationOverview({required this.driver, required this.vehicles});

  final VerificationState driver;
  final List<VerificationState> vehicles;

  factory VerificationOverview.fromJson(Map<String, dynamic> json) => VerificationOverview(
        driver: VerificationState.fromJson(
            (json['driver'] as Map?)?.cast<String, dynamic>() ?? const {}),
        vehicles: (json['vehicles'] as List? ?? [])
            .map((e) => VerificationState.fromJson((e as Map).cast<String, dynamic>()))
            .toList(),
      );
}

class Trip {
  const Trip({
    required this.id,
    required this.status,
    required this.agreedPriceUzs,
    required this.plannedKm,
    this.loadTitle,
    this.pickupCity,
    this.dropoffCity,
    this.carrierName,
    this.shipperName,
    this.plateNumber,
    this.vType,
    this.pickup,
    this.dropoff,
    this.currentPosition,
  });

  final String id;
  final String status;
  final int agreedPriceUzs;
  final double plannedKm;
  final String? loadTitle;
  final String? pickupCity;
  final String? dropoffCity;
  final String? carrierName;
  final String? shipperName;
  final String? plateNumber;
  final String? vType;
  final GeoPoint? pickup;
  final GeoPoint? dropoff;
  final GeoPoint? currentPosition;

  /// The API nests the load, vehicle and participants (see `_serialize_trip`
  /// in `backend/app/api/v1/trips.py`). This read the flat keys that shape
  /// never had, so every trip rendered as "— → —" with no title or plate.
  factory Trip.fromJson(Map<String, dynamic> json) {
    Map<String, dynamic> sub(String key) =>
        json[key] is Map ? (json[key] as Map).cast<String, dynamic>() : const {};
    final load = sub('load');
    final vehicle = sub('vehicle');

    return Trip(
      id: json['id']?.toString() ?? '',
      status: json['status']?.toString() ?? 'ASSIGNED',
      agreedPriceUzs: _toInt(json['agreed_price_uzs']),
      plannedKm: _toDouble(json['planned_km']),
      loadTitle: load['title']?.toString(),
      pickupCity: load['pickup_city']?.toString(),
      dropoffCity: load['dropoff_city']?.toString(),
      pickup: GeoPoint.tryParse(load['pickup']),
      dropoff: GeoPoint.tryParse(load['dropoff']),
      carrierName: sub('carrier')['name']?.toString(),
      shipperName: sub('shipper')['name']?.toString(),
      plateNumber: vehicle['plate_number']?.toString(),
      vType: vehicle['v_type']?.toString(),
      currentPosition: GeoPoint.tryParse(vehicle['location']),
    );
  }
}

class AppNotification {
  const AppNotification({
    required this.id,
    required this.kind,
    required this.title,
    required this.body,
    required this.payload,
    required this.createdAt,
    this.readAt,
  });

  final String id;
  final String kind;
  final String title;
  final String body;

  /// Deep-link target, e.g. {"screen": "load", "id": "..."}. Routed on rather
  /// than parsed out of the human-readable text.
  final Map<String, dynamic> payload;
  final DateTime? createdAt;
  final DateTime? readAt;

  bool get isUnread => readAt == null;

  factory AppNotification.fromJson(Map<String, dynamic> json) => AppNotification(
        id: json['id']?.toString() ?? '',
        kind: json['kind']?.toString() ?? 'SYSTEM',
        title: json['title']?.toString() ?? '',
        body: json['body']?.toString() ?? '',
        payload: (json['payload'] as Map?)?.cast<String, dynamic>() ?? const {},
        createdAt: _toDate(json['created_at']),
        readAt: _toDate(json['read_at']),
      );
}


/// One ranked (load, vehicle) pair from the matching engine.
///
/// The score is never shown on its own: `explanation` carries the reason keys
/// the engine emitted, and those are what the shipper actually reads. A bare
/// "79% match" is indistinguishable from a made-up number.
class LoadMatch {
  const LoadMatch({
    required this.rank,
    required this.vehicleId,
    required this.carrierName,
    required this.carrierRating,
    required this.completedTrips,
    required this.plateNumber,
    required this.vType,
    required this.totalScore,
    required this.deadheadKm,
    required this.totalKm,
    required this.isBackhaul,
    required this.emptyKmSaved,
    required this.suggestedPriceUzs,
    required this.explanation,
    required this.breakdown,
    this.makeModel,
    this.vehicleLocation,
    this.etaPickup,
  });

  final int rank;
  final String vehicleId;
  final String carrierName;
  final double carrierRating;
  final int completedTrips;
  final String plateNumber;
  final String vType;
  final double totalScore;
  final double deadheadKm;
  final double totalKm;
  final bool isBackhaul;
  final double emptyKmSaved;
  final int suggestedPriceUzs;
  final List<String> explanation;

  /// component -> contribution, already weighted. Ordered by the engine.
  final Map<String, double> breakdown;
  final String? makeModel;
  final GeoPoint? vehicleLocation;
  final DateTime? etaPickup;

  factory LoadMatch.fromJson(Map<String, dynamic> json) {
    final raw = json['score_breakdown'];
    final breakdown = <String, double>{};
    if (raw is Map) {
      for (final entry in raw.entries) {
        final value = entry.value;
        if (value is Map && value['contribution'] != null) {
          breakdown[entry.key.toString()] = _toDouble(value['contribution']);
        }
      }
    }

    return LoadMatch(
      rank: _toInt(json['rank']),
      vehicleId: json['vehicle_id']?.toString() ?? '',
      carrierName: json['carrier_name']?.toString() ?? '',
      carrierRating: _toDouble(json['carrier_rating']),
      completedTrips: _toInt(json['carrier_completed_trips']),
      plateNumber: json['plate_number']?.toString() ?? '',
      vType: json['v_type']?.toString() ?? 'OTHER',
      totalScore: _toDouble(json['total_score']),
      deadheadKm: _toDouble(json['deadhead_km']),
      totalKm: _toDouble(json['total_km']),
      isBackhaul: json['is_backhaul'] == true,
      emptyKmSaved: _toDouble(json['empty_km_saved']),
      suggestedPriceUzs: _toInt(json['suggested_price_uzs']),
      explanation:
          (json['explanation'] as List?)?.map((e) => e.toString()).toList() ??
              const [],
      breakdown: breakdown,
      makeModel: json['make_model']?.toString(),
      vehicleLocation: GeoPoint.tryParse(json['vehicle_location']),
      etaPickup: _toDate(json['eta_pickup']),
    );
  }
}

/// What the engine did, for the line under the results.
class MatchRun {
  const MatchRun({
    required this.matches,
    required this.candidatesEvaluated,
    required this.elapsedMs,
  });

  final List<LoadMatch> matches;
  final int candidatesEvaluated;
  final double elapsedMs;

  factory MatchRun.fromJson(Map<String, dynamic> json) {
    final stats = json['stats'];
    return MatchRun(
      matches: ((json['matches'] as List?) ?? [])
          .map((e) => LoadMatch.fromJson((e as Map).cast<String, dynamic>()))
          .toList(),
      candidatesEvaluated:
          stats is Map ? _toInt(stats['candidates_evaluated']) : 0,
      elapsedMs: stats is Map ? _toDouble(stats['elapsed_ms']) : 0,
    );
  }
}

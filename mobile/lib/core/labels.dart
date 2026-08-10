import 'package:flutter/widgets.dart';

import '../l10n/app_localizations.dart';
import '../shared/widgets.dart';
import 'models/models.dart';

/// Wire values translated into the user's language.
///
/// The backend speaks in stable uppercase codes — `TENT`, `IN_TRANSIT`,
/// `APPROVED` — and never in a language. That is deliberate: it means a new
/// locale is a change here and in the ARB files only, with no server release,
/// and it means these labels are available offline.
class Labels {
  const Labels._();

  static String vehicleType(BuildContext context, String? wire) {
    final l = L.of(context);
    return switch (wire) {
      'TENT' => l.vTypeTENT,
      'REEFER' => l.vTypeREEFER,
      'FLATBED' => l.vTypeFLATBED,
      'TANKER' => l.vTypeTANKER,
      'CONTAINER' => l.vTypeCONTAINER,
      'DUMP' => l.vTypeDUMP,
      'BOX' => l.vTypeBOX,
      'LOWBOY' => l.vTypeLOWBOY,
      'ISOTHERMAL' => l.vTypeISOTHERMAL,
      'VAN' => l.vTypeVAN,
      'PLATFORM' => l.vTypePLATFORM,
      _ => l.vTypeOTHER,
    };
  }

  /// Every body type the backend accepts, in the order a driver scans them —
  /// commonest first, `OTHER` last.
  static const vehicleTypes = [
    'TENT',
    'REEFER',
    'ISOTHERMAL',
    'FLATBED',
    'PLATFORM',
    'CONTAINER',
    'BOX',
    'VAN',
    'TANKER',
    'DUMP',
    'LOWBOY',
    'OTHER',
  ];

  static String cargoType(BuildContext context, String? wire) {
    final l = L.of(context);
    return switch (wire) {
      'PERISHABLE' => l.cargoPERISHABLE,
      'FRAGILE' => l.cargoFRAGILE,
      'HAZARDOUS' => l.cargoHAZARDOUS,
      'BULK' => l.cargoBULK,
      'LIQUID' => l.cargoLIQUID,
      'OVERSIZED' => l.cargoOVERSIZED,
      'LIVESTOCK' => l.cargoLIVESTOCK,
      _ => l.cargoGENERAL,
    };
  }

  static const cargoTypes = [
    'GENERAL',
    'PERISHABLE',
    'FRAGILE',
    'BULK',
    'LIQUID',
    'HAZARDOUS',
    'OVERSIZED',
    'LIVESTOCK',
  ];

  static String payment(BuildContext context, PaymentType type) {
    final l = L.of(context);
    return switch (type) {
      PaymentType.cash => l.payCash,
      PaymentType.bankTransfer => l.payTransfer,
      PaymentType.card => l.payCard,
      PaymentType.deferred => l.payDeferred,
    };
  }

  static String document(BuildContext context, DocumentKind kind) {
    final l = L.of(context);
    return switch (kind) {
      DocumentKind.vehiclePhoto => l.docVehiclePhoto,
      DocumentKind.techPassportFront => l.docTechPassportFront,
      DocumentKind.techPassportBack => l.docTechPassportBack,
      DocumentKind.driverLicense => l.docDriverLicense,
      DocumentKind.other => l.docOther,
    };
  }

  static String verification(BuildContext context, VerificationStatus status) {
    final l = L.of(context);
    return switch (status) {
      VerificationStatus.draft => l.verificationStatusDraft,
      VerificationStatus.pending => l.verificationStatusPending,
      VerificationStatus.approved => l.verificationStatusApproved,
      VerificationStatus.rejected => l.verificationStatusRejected,
      VerificationStatus.suspended => l.verificationStatusSuspended,
    };
  }

  static StatusTone verificationTone(VerificationStatus status) => switch (status) {
        VerificationStatus.approved => StatusTone.positive,
        VerificationStatus.pending => StatusTone.warning,
        VerificationStatus.rejected => StatusTone.negative,
        VerificationStatus.suspended => StatusTone.negative,
        VerificationStatus.draft => StatusTone.neutral,
      };

  /// A cargo load's lifecycle state.
  ///
  /// The pills used to print the raw enum — "MATCHED", "OPEN" — untranslated in
  /// all three languages, on the shipper's own list of loads.
  static String loadStatus(BuildContext context, String? wire) {
    final l = L.of(context);
    return switch (wire) {
      'DRAFT' => l.loadStatusDRAFT,
      'MATCHED' => l.loadStatusMATCHED,
      'IN_TRANSIT' => l.loadStatusIN_TRANSIT,
      'DELIVERED' => l.loadStatusDELIVERED,
      'CANCELLED' => l.loadStatusCANCELLED,
      'EXPIRED' => l.loadStatusEXPIRED,
      _ => l.loadStatusOPEN,
    };
  }

  /// A truck offer's state, for the market card.
  static String listingStatus(BuildContext context, String? wire) {
    final l = L.of(context);
    return switch (wire) {
      'BOOKED' => l.listingStatusBOOKED,
      'EXPIRED' => l.listingStatusEXPIRED,
      'CANCELLED' => l.listingStatusCANCELLED,
      _ => l.listingStatusACTIVE,
    };
  }

  /// The engine's reason keys, rendered as the chips a shipper reads.
  ///
  /// The keys carry their own numbers (`NEARBY_59KM`), so they are parsed
  /// rather than enumerated. Mirrors `frontend/lib/i18n.ts` — the two surfaces
  /// must explain a match the same way.
  static String explanation(BuildContext context, String key) {
    final l = L.of(context);

    String? capture(String pattern) =>
        RegExp(pattern).firstMatch(key)?.group(1);

    final backhaulKm = capture(r'^BACKHAUL_ELIMINATES_(\d+)KM$');
    if (backhaulKm != null) return l.reasonBackhaulEliminates(backhaulKm);

    final nearbyKm = capture(r'^NEARBY_(\d+)KM$');
    if (nearbyKm != null) return l.reasonNearby(nearbyKm);

    final underBudget = capture(r'^UNDER_BUDGET_BY_(\d+)$');
    if (underBudget != null) return l.reasonUnderBudget(underBudget);

    final utilisation = capture(r'^(\d+)_PERCENT_UTILIZATION$');
    if (utilisation != null) return l.reasonUtilization(utilisation);

    final earlyHours = capture(r'^ARRIVES_(\d+)H_EARLY$');
    if (earlyHours != null) return l.reasonArrivesEarly(earlyHours);

    if (key.startsWith('EXPERIENCED_WITH_')) return l.reasonExperienced;

    return switch (key) {
      'ALREADY_RETURNING_EMPTY' => l.reasonReturningEmpty,
      'WITHIN_BUDGET' => l.reasonWithinBudget,
      'TOP_RATED_CARRIER' => l.reasonTopRated,
      'MEETS_ALL_REQUIREMENTS' => l.reasonMeetsAll,
      // An unknown key is still better read than hidden: the engine may emit
      // one this build has not been taught yet.
      _ => key.replaceAll('_', ' ').toLowerCase(),
    };
  }

  /// The weighted components of a score, in the engine's own vocabulary.
  static String scoreComponent(BuildContext context, String key) {
    final l = L.of(context);
    return switch (key) {
      'proximity' => l.scoreProximity,
      'backhaul' => l.scoreBackhaul,
      'price_fit' => l.scorePriceFit,
      'reliability' => l.scoreReliability,
      'capacity_fit' => l.scoreCapacityFit,
      'cargo_affinity' => l.scoreCargoAffinity,
      _ => key.replaceAll('_', ' '),
    };
  }

  static String tripStatus(BuildContext context, String? wire) {
    final l = L.of(context);
    return switch (wire) {
      'AT_PICKUP' => l.tripStatusAT_PICKUP,
      'LOADED' => l.tripStatusLOADED,
      'IN_TRANSIT' => l.tripStatusIN_TRANSIT,
      'AT_DROPOFF' => l.tripStatusAT_DROPOFF,
      'DELIVERED' => l.tripStatusDELIVERED,
      'CANCELLED' => l.tripStatusCANCELLED,
      _ => l.tripStatusASSIGNED,
    };
  }

  static StatusTone tripTone(String? wire) => switch (wire) {
        'DELIVERED' => StatusTone.positive,
        'CANCELLED' => StatusTone.negative,
        'IN_TRANSIT' || 'LOADED' => StatusTone.info,
        _ => StatusTone.warning,
      };

  /// The next state a driver can move a trip into.
  ///
  /// The server owns the state machine; this only offers the one step that will
  /// be accepted, so the driver is never shown a button that returns an error.
  static String? nextTripStatus(String current) => switch (current) {
        'ASSIGNED' => 'AT_PICKUP',
        'AT_PICKUP' => 'LOADED',
        'LOADED' => 'IN_TRANSIT',
        'IN_TRANSIT' => 'AT_DROPOFF',
        'AT_DROPOFF' => 'DELIVERED',
        _ => null,
      };

  static String role(BuildContext context, String wire) {
    final l = L.of(context);
    return switch (wire) {
      'CARRIER' => l.roleDriver,
      'SHIPPER' => l.roleShipper,
      'LOGISTICIAN' => l.roleLogistician,
      _ => l.roleGuest,
    };
  }
}

/// Real Uzbek cities with their coordinates, mirroring `backend/app/seed/geo_uz.py`.
///
/// Held here rather than fetched because the list is stable, tiny, and needed
/// on the very first screen — including when the phone has no signal, which in
/// rural Uzbekistan is a normal condition rather than an edge case.
const uzCities = <String, (double, double)>{
  'Tashkent': (41.2995, 69.2401),
  'Samarkand': (39.6270, 66.9750),
  'Bukhara': (39.7747, 64.4286),
  'Namangan': (40.9983, 71.6726),
  'Andijan': (40.7821, 72.3442),
  'Nukus': (42.4531, 59.6103),
  'Fergana': (40.3842, 71.7843),
  'Qarshi': (38.8606, 65.7847),
  'Termez': (37.2242, 67.2783),
  'Urgench': (41.5500, 60.6333),
  'Navoiy': (40.0844, 65.3792),
  'Jizzakh': (40.1158, 67.8422),
  'Guliston': (40.4897, 68.7842),
  'Khiva': (41.3775, 60.3639),
};

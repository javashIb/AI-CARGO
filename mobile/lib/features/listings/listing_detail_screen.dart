import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:latlong2/latlong.dart';

import '../../core/format.dart';
import '../../core/labels.dart';
import '../../core/models/models.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';
import '../map/route_map.dart';

/// One truck from the market: what it is, and what it is offering.
///
/// The market list can only show a few chips per card, so the decision a
/// shipper actually makes — is this truck big enough, is it verified, when is
/// it free, what does it cost — had nowhere to happen. This is that screen.
class ListingDetailScreen extends ConsumerWidget {
  const ListingDetailScreen({super.key, required this.listingId});

  final String listingId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final data = ref.watch(listingDetailProvider(listingId));

    return Scaffold(
      appBar: AppBar(title: Text(l.listingsTitle)),
      body: data.when(
        loading: () => const SkeletonList(count: 3, height: 120),
        error: (error, _) => ErrorView(
          error: error,
          onRetry: () => ref.invalidate(listingDetailProvider(listingId)),
        ),
        data: (pair) => _Body(listing: pair.listing, vehicle: pair.vehicle),
      ),
    );
  }
}

class _Body extends StatelessWidget {
  const _Body({required this.listing, required this.vehicle});

  final VehicleListing listing;
  final Vehicle vehicle;

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final lc = Localizations.localeOf(context).languageCode;
    final origin = listing.origin;
    final dest = listing.dest;

    return ListView(
      padding: const EdgeInsets.only(bottom: 32),
      children: [
        if (origin != null)
          SizedBox(
            height: 220,
            child: RouteMap(
              points: [
                LatLng(origin.lat, origin.lng),
                // A listing with no destination is an open offer — show where
                // the truck is rather than a line to nowhere.
                if (dest != null) LatLng(dest.lat, dest.lng),
              ],
            ),
          ),
        Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      '${listing.originCity} → '
                      '${listing.destCity ?? l.listingAnyDestination}',
                      style: const TextStyle(
                          fontSize: 18, fontWeight: FontWeight.w700),
                    ),
                  ),
                  StatusPill(
                    label: Labels.verification(context, vehicle.verificationStatus),
                    tone: Labels.verificationTone(vehicle.verificationStatus),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              if (listing.pricePerKmUzs != null)
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: AppTheme.accent.withValues(alpha: 0.08),
                    borderRadius: BorderRadius.circular(14),
                    border:
                        Border.all(color: AppTheme.accent.withValues(alpha: 0.3)),
                  ),
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(l.listingPricePerKm,
                          style: const TextStyle(
                              color: AppTheme.muted, fontSize: 13)),
                      Text(
                        listing.currency == 'USD' && listing.pricePerKm != null
                            ? '\$${listing.pricePerKm!.toStringAsFixed(2)}'
                            : Fmt.uzs(listing.pricePerKmUzs!, locale: lc),
                        style: const TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w700,
                          color: AppTheme.accent,
                          fontFeatures: [FontFeature.tabularFigures()],
                        ),
                      ),
                    ],
                  ),
                ),
              const SizedBox(height: 20),
              _Section(title: l.listingOffer),
              _Row(
                label: l.listingFreeCapacity,
                value: Fmt.kg(listing.freeCapacityKg, locale: lc),
              ),
              _Row(label: l.loadVolume, value: Fmt.m3(listing.freeVolumeM3, locale: lc)),
              _Row(
                  label: l.listingAvailableFrom,
                  value: Fmt.fullDate(listing.availableFrom, locale: lc)),
              _Row(
                  label: l.listingAvailableUntil,
                  value: Fmt.fullDate(listing.availableUntil, locale: lc)),
              if (listing.note != null && listing.note!.isNotEmpty)
                _Row(label: l.bidMessage, value: listing.note!),
              const SizedBox(height: 20),
              _Section(title: l.vehicleTitle),
              _Row(label: l.vehiclePlate, value: vehicle.plateNumber),
              if (vehicle.displayName != vehicle.plateNumber)
                _Row(label: l.vehicleMake, value: vehicle.displayName),
              _Row(
                label: l.filterVehicleType,
                value: Labels.vehicleType(context, vehicle.vType),
              ),
              _Row(
                label: l.vehicleCapacity,
                value: Fmt.kg(vehicle.capacityKg, locale: lc),
              ),
              _Row(label: l.vehicleVolume, value: Fmt.m3(vehicle.volumeM3, locale: lc)),
              if (vehicle.productionYear != null)
                _Row(
                    label: l.vehicleYear, value: '${vehicle.productionYear}'),
              if (vehicle.hasTrailer)
                _Row(
                  label: l.vehicleTrailer,
                  value: vehicle.trailerType ?? l.loadBodyAny,
                ),
              const SizedBox(height: 20),
              _Section(title: l.roleDriver),
              if (listing.carrierName != null)
                _Row(label: l.profileName, value: listing.carrierName!),
              if (listing.carrierRating != null)
                _Row(
                  label: l.profileRating,
                  value: '★ ${listing.carrierRating!.toStringAsFixed(1)}',
                ),
            ],
          ),
        ),
      ],
    );
  }
}

class _Section extends StatelessWidget {
  const _Section({required this.title});

  final String title;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 4),
      child: Text(title,
          style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
    );
  }
}

class _Row extends StatelessWidget {
  const _Row({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 7),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            child: Text(label,
                style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
          ),
          Flexible(
            child: Text(
              value,
              textAlign: TextAlign.right,
              style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500),
            ),
          ),
        ],
      ),
    );
  }
}

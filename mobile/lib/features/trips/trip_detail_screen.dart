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

final _tripProvider =
    FutureProvider.autoDispose.family<Map<String, dynamic>, String>((ref, id) async {
  ref.watch(authProvider);
  return ref.watch(tripsRepositoryProvider).detail(id);
});

/// One trip: where the truck is, and — for the driver — the one button that
/// moves it to the next state.
class TripDetailScreen extends ConsumerWidget {
  const TripDetailScreen({super.key, required this.tripId});

  final String tripId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final trip = ref.watch(_tripProvider(tripId));

    return Scaffold(
      appBar: AppBar(title: Text(l.tripsTitle)),
      body: trip.when(
        loading: () => const SkeletonList(count: 3, height: 120),
        error: (error, _) =>
            ErrorView(error: error, onRetry: () => ref.invalidate(_tripProvider(tripId))),
        data: (data) => _Body(tripId: tripId, data: data),
      ),
    );
  }
}

class _Body extends ConsumerStatefulWidget {
  const _Body({required this.tripId, required this.data});

  final String tripId;
  final Map<String, dynamic> data;

  @override
  ConsumerState<_Body> createState() => _BodyState();
}

class _BodyState extends ConsumerState<_Body> {
  bool _busy = false;

  Future<void> _advance(String next) async {
    setState(() => _busy = true);
    try {
      await ref.read(tripsRepositoryProvider).advance(widget.tripId, next);
      if (!mounted) return;
      ref.invalidate(_tripProvider(widget.tripId));
      ref.invalidate(tripsProvider('carrier'));
    } catch (error) {
      if (mounted) showApiError(context, error);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final data = widget.data;
    final auth = ref.watch(authProvider);
    final lc = Localizations.localeOf(context).languageCode;
    final status = data['status']?.toString() ?? 'ASSIGNED';

    // The payload nests the load, the vehicle and both participants; these
    // used to be read as flat keys, so the map and every row below it was
    // silently blank on a real trip.
    final trip = Trip.fromJson(data);
    final pickup = trip.pickup;
    final dropoff = trip.dropoff;
    final current = trip.currentPosition;

    // The breadcrumb trail the backend records as the truck reports position.
    final trail = ((data['trail'] as List?) ?? [])
        .map(GeoPoint.tryParse)
        .whereType<GeoPoint>()
        .map((p) => LatLng(p.lat, p.lng))
        .toList();

    final isDriver = auth.user?.hasRole('CARRIER') ?? false;
    final next = Labels.nextTripStatus(status);

    return ListView(
      padding: const EdgeInsets.only(bottom: 32),
      children: [
        if (pickup != null && dropoff != null)
          SizedBox(
            height: 260,
            child: RouteMap(
              points: trail.isNotEmpty
                  ? trail
                  : [
                      LatLng(pickup.lat, pickup.lng),
                      LatLng(dropoff.lat, dropoff.lng),
                    ],
              currentPosition:
                  current == null ? null : LatLng(current.lat, current.lng),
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
                      '${trip.pickupCity ?? '—'} → ${trip.dropoffCity ?? '—'}',
                      style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
                    ),
                  ),
                  StatusPill(
                    label: Labels.tripStatus(context, status),
                    tone: Labels.tripTone(status),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              if (trip.loadTitle != null)
                _Row(label: l.loadTitleLabel, value: trip.loadTitle!),
              _Row(
                // Not the budget — the price the two sides settled on.
                label: l.tripAgreedPrice,
                value: Fmt.uzs(trip.agreedPriceUzs, locale: lc),
              ),
              _Row(
                label: l.tripPlannedKm,
                value: Fmt.km(trip.plannedKm, locale: lc),
              ),
              if (trip.plateNumber != null)
                _Row(
                  label: l.vehiclePlate,
                  value: trip.vType == null
                      ? trip.plateNumber!
                      : '${trip.plateNumber} · '
                          '${Labels.vehicleType(context, trip.vType!)}',
                ),
              if (trip.carrierName != null)
                _Row(label: l.roleDriver, value: trip.carrierName!),
              if (trip.shipperName != null)
                _Row(label: l.roleShipper, value: trip.shipperName!),
              const SizedBox(height: 24),
              if (isDriver && next != null)
                FilledButton(
                  onPressed: _busy ? null : () => _advance(next),
                  child: _busy
                      ? const SizedBox(
                          height: 20,
                          width: 20,
                          child: CircularProgressIndicator(strokeWidth: 2))
                      : Text('${l.tripUpdateStatus}: '
                          '${Labels.tripStatus(context, next)}'),
                ),
            ],
          ),
        ),
      ],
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
        children: [
          Expanded(
            child: Text(label,
                style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
          ),
          Text(value,
              style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500)),
        ],
      ),
    );
  }
}

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/format.dart';
import '../../core/labels.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';

/// The same route means two different things.
///
/// A driver opens this to see the jobs they took; a shipper opens it to see
/// where their cargo is. The scope decides which, and the title follows — a
/// generic "trips" list would serve neither well.
class TripsScreen extends ConsumerWidget {
  const TripsScreen({super.key, required this.scope});

  final String scope;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final trips = ref.watch(tripsProvider(scope));
    final lc = Localizations.localeOf(context).languageCode;

    return Scaffold(
      appBar: AppBar(title: Text(scope == 'carrier' ? l.tripsTitle : l.navTrips)),
      body: RefreshIndicator(
        onRefresh: () async => ref.invalidate(tripsProvider(scope)),
        child: trips.when(
          loading: () => const SkeletonList(),
          error: (error, _) =>
              ErrorView(error: error, onRetry: () => ref.invalidate(tripsProvider(scope))),
          data: (items) => items.isEmpty
              ? EmptyView(icon: Icons.route_outlined, message: l.emptyGeneric)
              : ListView.separated(
                  padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
                  itemCount: items.length,
                  separatorBuilder: (_, __) => const SizedBox(height: 12),
                  itemBuilder: (_, index) {
                    final trip = items[index];
                    return InkWell(
                      onTap: () => context.push('/trips/${trip.id}'),
                      borderRadius: BorderRadius.circular(14),
                      child: Container(
                        padding: const EdgeInsets.all(14),
                        decoration: BoxDecoration(
                          color: AppTheme.surface,
                          borderRadius: BorderRadius.circular(14),
                          border: Border.all(color: AppTheme.surfaceHigh),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Expanded(
                                  child: Text(
                                    '${trip.pickupCity ?? '—'} → ${trip.dropoffCity ?? '—'}',
                                    overflow: TextOverflow.ellipsis,
                                    style: const TextStyle(
                                        fontSize: 15, fontWeight: FontWeight.w600),
                                  ),
                                ),
                                StatusPill(
                                  label: Labels.tripStatus(context, trip.status),
                                  tone: Labels.tripTone(trip.status),
                                ),
                              ],
                            ),
                            if (trip.loadTitle != null) ...[
                              const SizedBox(height: 4),
                              Text(trip.loadTitle!,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(
                                      color: AppTheme.muted, fontSize: 12)),
                            ],
                            const SizedBox(height: 10),
                            Row(
                              children: [
                                Text(Fmt.km(trip.plannedKm, locale: lc),
                                    style: const TextStyle(
                                        color: AppTheme.muted, fontSize: 12)),
                                const Spacer(),
                                Text(
                                  Fmt.uzs(trip.agreedPriceUzs, locale: lc),
                                  style: const TextStyle(
                                    fontWeight: FontWeight.w700,
                                    color: AppTheme.accent,
                                    fontFeatures: [FontFeature.tabularFigures()],
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    );
                  },
                ),
        ),
      ),
    );
  }
}

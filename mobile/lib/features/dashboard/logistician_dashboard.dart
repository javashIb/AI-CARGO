import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/format.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';
import '../listings/listing_card.dart';
import '../loads/load_card.dart';

/// The broker's view: both sides of the market at once.
///
/// A logistician owns no trucks and posts no cargo of their own — their job is
/// to see demand and supply together and put them together. So this is the one
/// dashboard that shows two lists rather than one, and it leads with the
/// platform-wide numbers that say whether there is anything to work with today.
class LogisticianDashboard extends ConsumerWidget {
  const LogisticianDashboard({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final lc = Localizations.localeOf(context).languageCode;
    final loads = ref.watch(loadsProvider);
    final listings = ref.watch(listingsProvider(false));
    final stats = ref.watch(publicStatsProvider);

    return Scaffold(
      appBar: AppBar(title: Text(l.logisticianHomeTitle)),
      body: RefreshIndicator(
        onRefresh: () async {
          ref.invalidate(loadsProvider);
          ref.invalidate(listingsProvider(false));
          ref.invalidate(publicStatsProvider);
        },
        child: ListView(
          padding: const EdgeInsets.only(bottom: 24),
          children: [
            stats.maybeWhen(
              data: (data) => Padding(
                padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
                child: Row(
                  children: [
                    Expanded(
                      child: StatTile(
                        label: l.logisticianOpenLoads,
                        value: '${data['open_loads'] ?? 0}',
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: StatTile(
                        label: l.logisticianAvailableTrucks,
                        // The endpoint calls this `vehicles`; reading a key that does not
                        // exist rendered a permanent 0.
                        value: '${data['vehicles'] ?? 0}',
                        tone: AppTheme.route,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: StatTile(
                        // Was the bare string 'km' — untranslated, and it
                        // never said what the number counted.
                        label: l.logisticianEmptyKmSaved,
                        value: Fmt.km(
                          ((data['empty_km_saved'] as num?) ?? 0).round(),
                          locale: lc,
                        ),
                        tone: AppTheme.accent,
                      ),
                    ),
                  ],
                ),
              ),
              orElse: () => const SizedBox.shrink(),
            ),

            _SectionHeader(
              title: l.logisticianOpenLoads,
              onSeeAll: () => context.push('/loads/new'),
              actionLabel: null,
            ),
            loads.when(
              loading: () => const SkeletonList(count: 2, height: 96, nested: true),
              error: (error, _) => SizedBox(
                height: 180,
                child: ErrorView(error: error, onRetry: () => ref.invalidate(loadsProvider)),
              ),
              data: (items) => items.isEmpty
                  ? SizedBox(height: 140, child: EmptyView(message: l.emptyGeneric))
                  : Column(
                      children: [
                        for (final load in items.take(5))
                          Padding(
                            padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
                            child: LoadCard(
                              load: load,
                              onTap: () => context.push('/loads/${load.id}'),
                            ),
                          ),
                      ],
                    ),
            ),

            _SectionHeader(title: l.logisticianAvailableTrucks),
            listings.when(
              loading: () => const SkeletonList(count: 2, height: 96, nested: true),
              error: (error, _) => SizedBox(
                height: 180,
                child: ErrorView(
                  error: error,
                  onRetry: () => ref.invalidate(listingsProvider(false)),
                ),
              ),
              data: (items) => items.isEmpty
                  ? SizedBox(height: 140, child: EmptyView(message: l.emptyGeneric))
                  : Column(
                      children: [
                        for (final listing in items.take(5))
                          Padding(
                            padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
                            child: ListingCard(listing: listing),
                          ),
                      ],
                    ),
            ),
          ],
        ),
      ),
    );
  }
}

class _SectionHeader extends StatelessWidget {
  const _SectionHeader({required this.title, this.onSeeAll, this.actionLabel});

  final String title;
  final VoidCallback? onSeeAll;
  final String? actionLabel;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 24, 16, 8),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(title, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600)),
          if (onSeeAll != null && actionLabel != null)
            TextButton(onPressed: onSeeAll, child: Text(actionLabel!)),
        ],
      ),
    );
  }
}

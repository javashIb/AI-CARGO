import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';
import '../loads/load_card.dart';

/// What a cargo owner opens the app for: where are my shipments, and post another.
class ShipperDashboard extends ConsumerWidget {
  const ShipperDashboard({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final myLoads = ref.watch(myLoadsProvider);

    return Scaffold(
      appBar: AppBar(title: Text(l.shipperHomeTitle)),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => context.push('/loads/new'),
        backgroundColor: AppTheme.accent,
        foregroundColor: const Color(0xFF042F2E),
        icon: const Icon(Icons.add),
        label: Text(l.shipperPostLoad),
      ),
      body: RefreshIndicator(
        onRefresh: () async => ref.invalidate(myLoadsProvider),
        child: myLoads.when(
          loading: () => const SkeletonList(),
          error: (error, _) =>
              ErrorView(error: error, onRetry: () => ref.invalidate(myLoadsProvider)),
          data: (loads) {
            final open = loads.where((l) => l.status == 'OPEN').length;
            final transit = loads.where((l) => l.status == 'IN_TRANSIT').length;
            final delivered = loads.where((l) => l.status == 'DELIVERED').length;

            return ListView(
              padding: const EdgeInsets.only(bottom: 96),
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
                  child: Row(
                    children: [
                      Expanded(
                        child: StatTile(label: l.shipperStatsOpen, value: '$open'),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: StatTile(
                          label: l.shipperStatsInTransit,
                          value: '$transit',
                          tone: AppTheme.route,
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: StatTile(
                          label: l.shipperStatsDelivered,
                          value: '$delivered',
                          tone: AppTheme.accent,
                        ),
                      ),
                    ],
                  ),
                ),
                if (loads.isEmpty)
                  SizedBox(
                    height: 320,
                    child: EmptyView(
                      icon: Icons.inventory_2_outlined,
                      message: l.emptyGeneric,
                      action: FilledButton(
                        onPressed: () => context.push('/loads/new'),
                        child: Text(l.shipperPostLoad),
                      ),
                    ),
                  )
                else
                  for (final load in loads)
                    Padding(
                      padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
                      child: LoadCard(
                        load: load,
                        showStatus: true,
                        onTap: () => context.push('/loads/${load.id}'),
                      ),
                    ),
              ],
            );
          },
        ),
      ),
    );
  }
}

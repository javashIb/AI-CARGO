import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/format.dart';
import '../../core/labels.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';

/// The driver's fleet, each truck showing where it stands in verification.
class VehiclesScreen extends ConsumerWidget {
  const VehiclesScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final vehicles = ref.watch(myVehiclesProvider);
    final lc = Localizations.localeOf(context).languageCode;

    return Scaffold(
      appBar: AppBar(title: Text(l.profileMyVehicles)),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => context.push('/vehicles/new'),
        icon: const Icon(Icons.add),
        label: Text(l.vehicleAdd),
      ),
      body: RefreshIndicator(
        onRefresh: () async => ref.invalidate(myVehiclesProvider),
        child: vehicles.when(
          loading: () => const SkeletonList(),
          error: (error, _) =>
              ErrorView(error: error, onRetry: () => ref.invalidate(myVehiclesProvider)),
          data: (list) => list.isEmpty
              ? EmptyView(
                  icon: Icons.local_shipping_outlined,
                  message: l.driverNoVehicle,
                  action: FilledButton(
                    onPressed: () => context.push('/vehicles/new'),
                    child: Text(l.vehicleAdd),
                  ),
                )
              : ListView.separated(
                  padding: const EdgeInsets.fromLTRB(16, 16, 16, 96),
                  itemCount: list.length,
                  separatorBuilder: (_, __) => const SizedBox(height: 12),
                  itemBuilder: (_, index) {
                    final vehicle = list[index];
                    return InkWell(
                      onTap: () => context.push('/verification'),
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
                                    vehicle.plateNumber,
                                    style: const TextStyle(
                                        fontSize: 16, fontWeight: FontWeight.w700),
                                  ),
                                ),
                                StatusPill(
                                  label: Labels.verification(
                                      context, vehicle.verificationStatus),
                                  tone: Labels.verificationTone(
                                      vehicle.verificationStatus),
                                ),
                              ],
                            ),
                            const SizedBox(height: 4),
                            Text(
                              '${vehicle.displayName} · '
                              '${Labels.vehicleType(context, vehicle.vType)}',
                              style: const TextStyle(color: AppTheme.muted, fontSize: 12),
                            ),
                            const SizedBox(height: 10),
                            Row(
                              children: [
                                Text(Fmt.kg(vehicle.capacityKg, locale: lc),
                                    style: const TextStyle(fontSize: 12)),
                                const SizedBox(width: 12),
                                Text(Fmt.m3(vehicle.volumeM3, locale: lc),
                                    style: const TextStyle(fontSize: 12)),
                                if (vehicle.productionYear != null) ...[
                                  const SizedBox(width: 12),
                                  Text('${vehicle.productionYear}',
                                      style: const TextStyle(fontSize: 12)),
                                ],
                              ],
                            ),
                            if (vehicle.rejectionReason != null) ...[
                              const SizedBox(height: 10),
                              Text(
                                vehicle.rejectionReason!,
                                style: const TextStyle(color: AppTheme.danger, fontSize: 12),
                              ),
                            ],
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

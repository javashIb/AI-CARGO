import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/labels.dart';
import '../../core/models/models.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';
import '../loads/load_card.dart';

/// What a driver opens the app for: am I cleared to work, and what work is there.
///
/// Verification comes first and is impossible to miss. A driver who is not
/// approved cannot bid on anything, so burying that below a list of jobs they
/// cannot take would waste their time and read as the app being broken.
class DriverDashboard extends ConsumerWidget {
  const DriverDashboard({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final auth = ref.watch(authProvider);
    final user = auth.user;
    final loads = ref.watch(loadsProvider);
    final vehicles = ref.watch(myVehiclesProvider);

    return Scaffold(
      appBar: AppBar(title: Text(l.driverHomeTitle)),
      body: RefreshIndicator(
        onRefresh: () async {
          ref.invalidate(loadsProvider);
          ref.invalidate(myVehiclesProvider);
          await ref.read(authProvider.notifier).refreshUser();
        },
        child: ListView(
          padding: const EdgeInsets.only(bottom: 24),
          children: [
            if (user != null) _VerificationCard(user: user),
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
              child: Row(
                children: [
                  Expanded(
                    child: StatTile(
                      label: l.driverStatsTrips,
                      value: '${user?.completedTrips ?? 0}',
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: StatTile(
                      label: l.driverStatsRating,
                      value: (user?.rating ?? 0).toStringAsFixed(1),
                      tone: AppTheme.accent,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: vehicles.maybeWhen(
                      data: (list) => StatTile(
                        label: l.vehicleTitle,
                        value: '${list.length}',
                      ),
                      orElse: () => StatTile(label: l.vehicleTitle, value: '—'),
                    ),
                  ),
                ],
              ),
            ),

            // A driver with no truck cannot be verified and cannot bid, so this
            // is the one action worth interrupting for.
            vehicles.maybeWhen(
              data: (list) => list.isEmpty
                  ? Padding(
                      padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
                      child: _CallToAction(
                        icon: Icons.local_shipping_outlined,
                        title: l.driverNoVehicle,
                        action: l.driverAddVehicle,
                        onTap: () => context.push('/vehicles/new'),
                      ),
                    )
                  : const SizedBox.shrink(),
              orElse: () => const SizedBox.shrink(),
            ),

            Padding(
              padding: const EdgeInsets.fromLTRB(16, 24, 16, 8),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(l.loadsTitle,
                      style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600)),
                  TextButton.icon(
                    onPressed: () => context.push('/listings/new'),
                    icon: const Icon(Icons.add, size: 16),
                    label: Text(l.listingPublish),
                  ),
                ],
              ),
            ),

            loads.when(
              loading: () => const SkeletonList(count: 3, nested: true),
              error: (error, _) => SizedBox(
                height: 220,
                child: ErrorView(
                  error: error,
                  onRetry: () => ref.invalidate(loadsProvider),
                ),
              ),
              data: (items) => items.isEmpty
                  ? SizedBox(
                      height: 200,
                      child: EmptyView(message: l.emptyGeneric),
                    )
                  : Column(
                      children: [
                        for (final load in items.take(8))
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
          ],
        ),
      ),
    );
  }
}

class _VerificationCard extends StatelessWidget {
  const _VerificationCard({required this.user});

  final AppUser user;

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final status = user.verificationStatus;
    if (status == VerificationStatus.approved) return const SizedBox.shrink();

    final (body, tone) = switch (status) {
      VerificationStatus.pending => (l.verificationPendingBody, AppTheme.warning),
      VerificationStatus.rejected => (
          l.verificationRejectedBody(user.rejectionReason ?? '—'),
          AppTheme.danger
        ),
      VerificationStatus.suspended => (l.verificationStatusSuspended, AppTheme.danger),
      _ => (l.loadNeedsVerification, AppTheme.warning),
    };

    return Container(
      margin: const EdgeInsets.fromLTRB(16, 12, 16, 0),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: tone.withValues(alpha: 0.10),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: tone.withValues(alpha: 0.4)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.verified_user_outlined, color: tone, size: 20),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  Labels.verification(context, status),
                  style: TextStyle(color: tone, fontWeight: FontWeight.w600),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(body, style: const TextStyle(color: AppTheme.muted, fontSize: 13, height: 1.4)),
          if (status != VerificationStatus.pending) ...[
            const SizedBox(height: 12),
            SizedBox(
              width: double.infinity,
              child: FilledButton(
                onPressed: () => context.push('/verification'),
                child: Text(l.verificationSubmit),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _CallToAction extends StatelessWidget {
  const _CallToAction({
    required this.icon,
    required this.title,
    required this.action,
    required this.onTap,
  });

  final IconData icon;
  final String title;
  final String action;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppTheme.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.surfaceHigh),
      ),
      child: Row(
        children: [
          Icon(icon, color: AppTheme.route),
          const SizedBox(width: 12),
          Expanded(child: Text(title, style: const TextStyle(fontSize: 13))),
          TextButton(onPressed: onTap, child: Text(action)),
        ],
      ),
    );
  }
}

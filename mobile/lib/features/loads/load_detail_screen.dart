import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:latlong2/latlong.dart';

import '../../core/format.dart';
import '../../core/labels.dart';
import '../../core/models/models.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';
import '../map/route_map.dart';

/// One load in full, with its route on the map and — for an approved driver
/// with a truck — the button to bid on it.
class LoadDetailScreen extends ConsumerWidget {
  const LoadDetailScreen({super.key, required this.loadId});

  final String loadId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final load = ref.watch(loadDetailProvider(loadId));

    return Scaffold(
      appBar: AppBar(title: Text(l.loadsTitle)),
      body: load.when(
        loading: () => const SkeletonList(count: 3, height: 120),
        error: (error, _) =>
            ErrorView(error: error, onRetry: () => ref.invalidate(loadDetailProvider(loadId))),
        data: (data) => _Body(load: data),
      ),
    );
  }
}

class _Body extends ConsumerWidget {
  const _Body({required this.load});

  final CargoLoad load;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final auth = ref.watch(authProvider);
    final lc = Localizations.localeOf(context).languageCode;
    final isDriver = auth.user?.hasRole('CARRIER') ?? false;
    final isOwner = auth.user?.id == load.shipperId;
    // A logistician owns no cargo and no trucks — brokering the two is the
    // whole role, so the matching engine has to be reachable from any load,
    // not only from one the viewer posted.
    final canBroker =
        isOwner || (auth.user?.hasRole('LOGISTICIAN') ?? false);

    return ListView(
      padding: const EdgeInsets.only(bottom: 32),
      children: [
        if (load.pickup != null && load.dropoff != null)
          SizedBox(
            height: 220,
            child: RouteMap(
              points: [
                LatLng(load.pickup!.lat, load.pickup!.lng),
                LatLng(load.dropoff!.lat, load.dropoff!.lng),
              ],
            ),
          ),
        Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(load.title,
                  style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
              const SizedBox(height: 6),
              Row(
                children: [
                  Text(load.pickupCity, style: const TextStyle(fontSize: 15)),
                  const Padding(
                    padding: EdgeInsets.symmetric(horizontal: 8),
                    child: Icon(Icons.arrow_forward, size: 15, color: AppTheme.route),
                  ),
                  Text(load.dropoffCity, style: const TextStyle(fontSize: 15)),
                  const Spacer(),
                  Text(Fmt.km(load.routeKm, locale: lc),
                      style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
                ],
              ),
              const SizedBox(height: 20),
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: AppTheme.accent.withValues(alpha: 0.08),
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: AppTheme.accent.withValues(alpha: 0.3)),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(l.loadBudget,
                        style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
                    Text(
                      // Both ends in full, unit once. Abbreviating only the
                      // lower bound produced "2.1 M – 2 600 000 so'm", which
                      // reads as two different kinds of number.
                      '${Fmt.grouped(load.budgetMinUzs)} – '
                      '${Fmt.uzs(load.budgetMaxUzs, locale: lc)}',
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
              _Row(label: l.loadWeight, value: Fmt.kg(load.weightKg, locale: lc)),
              _Row(label: l.loadVolume, value: Fmt.m3(load.volumeM3, locale: lc)),
              _Row(
                  label: l.loadCargoType,
                  value: Labels.cargoType(context, load.cargoType)),
              _Row(
                label: l.loadPaymentType,
                value: Labels.payment(context, load.paymentType),
              ),
              _Row(
                label: l.loadBodyType,
                value: load.allowedVTypes.isEmpty
                    ? l.loadBodyAny
                    : load.allowedVTypes
                        .map((t) => Labels.vehicleType(context, t))
                        .join(', '),
              ),
              _Row(label: l.loadPickupAddress, value: load.pickupCity),
              _Row(label: l.loadDropoffAddress, value: load.dropoffCity),
              _Row(label: l.loadPickupFrom, value: Fmt.fullDate(load.pickupFrom, locale: lc)),
              _Row(label: l.loadPickupUntil, value: Fmt.fullDate(load.pickupUntil, locale: lc)),
              _Row(label: l.loadDeliverBy, value: Fmt.fullDate(load.deliverBy, locale: lc)),
              if (load.shipperName != null)
                _Row(label: l.roleShipper, value: load.shipperName!),
              const SizedBox(height: 24),
              if (!auth.isAuthenticated)
                FilledButton(
                  onPressed: () => context.push('/onboarding/role'),
                  child: Text(l.guestSignUp),
                )
              else if (isDriver && load.status == 'OPEN')
                _BidButton(load: load),
              if (isOwner && load.status == 'OPEN') ...[
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  onPressed: () =>
                      context.push('/loads/${load.id}/edit', extra: load),
                  icon: const Icon(Icons.edit_outlined, size: 18),
                  label: Text(l.loadEdit),
                ),
              ],
              if (canBroker && load.status == 'OPEN') ...[
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  onPressed: () => context.push('/loads/${load.id}/matches'),
                  icon: const Icon(Icons.auto_awesome, size: 18),
                  label: Text(l.matchFind),
                ),
              ],
              // Offers stay with the shipper who posted the load. The server
              // enforces the same rule; this only avoids a request that would
              // be refused.
              if (isOwner) _ReceivedBids(load: load),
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
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            flex: 4,
            child: Text(label,
                style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
          ),
          Expanded(
            flex: 5,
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

/// Bidding, gated on verification.
///
/// The server refuses an unverified driver anyway; checking here means the user
/// is told what to do about it instead of being handed a rejection after
/// filling in a price.
class _BidButton extends ConsumerWidget {
  const _BidButton({required this.load});

  final CargoLoad load;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = L.of(context);
    final user = ref.watch(authProvider).user;

    if (user != null && !user.verificationStatus.canBid) {
      return Column(
        children: [
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: AppTheme.warning.withValues(alpha: 0.10),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppTheme.warning.withValues(alpha: 0.35)),
            ),
            child: Row(
              children: [
                const Icon(Icons.lock_outline, color: AppTheme.warning, size: 18),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(l.loadNeedsVerification,
                      style: const TextStyle(fontSize: 13)),
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          OutlinedButton(
            onPressed: () => context.push('/verification'),
            child: Text(l.verificationTitle),
          ),
        ],
      );
    }

    return FilledButton(
      onPressed: () => _openBidSheet(context, ref),
      child: Text(l.loadApply),
    );
  }

  void _openBidSheet(BuildContext context, WidgetRef ref) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: AppTheme.background,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => _BidSheet(load: load),
    );
  }
}

class _BidSheet extends ConsumerStatefulWidget {
  const _BidSheet({required this.load});

  final CargoLoad load;

  @override
  ConsumerState<_BidSheet> createState() => _BidSheetState();
}

class _BidSheetState extends ConsumerState<_BidSheet> {
  late final TextEditingController _amount =
      TextEditingController(text: widget.load.budgetMaxUzs.toString());
  final _message = TextEditingController();
  String? _vehicleId;
  bool _busy = false;

  @override
  void dispose() {
    _amount.dispose();
    _message.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final l = L.of(context);
    final amount = int.tryParse(_amount.text.replaceAll(RegExp(r'\D'), '')) ?? 0;
    if (_vehicleId == null || amount <= 0) return;

    setState(() => _busy = true);
    try {
      await ref.read(loadsRepositoryProvider).bid(
            loadId: widget.load.id,
            vehicleId: _vehicleId!,
            amountUzs: amount,
            message: _message.text.trim(),
          );
      if (!mounted) return;
      Navigator.of(context).pop();
      showSuccess(context, l.loadApplied);
    } catch (error) {
      if (mounted) showApiError(context, error);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final vehicles = ref.watch(myVehiclesProvider);

    return Padding(
      padding: EdgeInsets.only(
        left: 20,
        right: 20,
        top: 20,
        bottom: MediaQuery.of(context).viewInsets.bottom + 20,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(l.loadApply,
              style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
          const SizedBox(height: 16),
          vehicles.when(
            loading: () => const LinearProgressIndicator(),
            error: (error, _) => ErrorView(error: error),
            data: (list) {
              // Only approved trucks may be offered — the server rejects the
              // rest, so listing them would only produce a confusing failure.
              final usable =
                  list.where((v) => v.verificationStatus.canBid).toList();
              if (usable.isEmpty) {
                return EmptyView(message: l.driverNoVehicle);
              }
              _vehicleId ??= usable.first.id;
              return DropdownButtonFormField<String>(
                initialValue: _vehicleId,
                isExpanded: true,
                dropdownColor: AppTheme.surface,
                decoration: InputDecoration(labelText: l.vehicleTitle),
                items: [
                  for (final vehicle in usable)
                    DropdownMenuItem(
                      value: vehicle.id,
                      child: Text(vehicle.pickerLabel),
                    ),
                ],
                onChanged: (value) => setState(() => _vehicleId = value),
              );
            },
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _amount,
            keyboardType: TextInputType.number,
            decoration: InputDecoration(
              labelText: l.loadApplyPrice,
              suffixText: l.currencyUZS,
            ),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _message,
            maxLines: 2,
            decoration: InputDecoration(labelText: l.listingNote),
          ),
          const SizedBox(height: 20),
          FilledButton(
            // Disabled until a truck is chosen: the handler returns early
            // without one, so an enabled button would silently do nothing.
            onPressed: (_busy || _vehicleId == null) ? null : _submit,
            child: _busy
                ? const SizedBox(
                    height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2))
                : Text(l.actionSubmit),
          ),
        ],
      ),
    );
  }
}


/// Offers on the shipper's own load, with the one action that turns a match
/// into a commitment.
class _ReceivedBids extends ConsumerStatefulWidget {
  const _ReceivedBids({required this.load});

  final CargoLoad load;

  @override
  ConsumerState<_ReceivedBids> createState() => _ReceivedBidsState();
}

class _ReceivedBidsState extends ConsumerState<_ReceivedBids> {
  /// Which bid is being accepted, so the tapped row shows progress and every
  /// row is disabled — accepting twice would race the server's transaction.
  String? _accepting;

  Future<void> _accept(Bid bid) async {
    final l = L.of(context);
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: AppTheme.surface,
        title: Text(l.bidAccept),
        content: Text(l.bidAcceptConfirm),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(l.actionCancel),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(l.bidAccept),
          ),
        ],
      ),
    );
    if (confirmed != true) return;

    setState(() => _accepting = bid.id);
    try {
      await ref.read(loadsRepositoryProvider).acceptBid(bid.id);
      if (!mounted) return;
      ref.invalidate(loadBidsProvider(widget.load.id));
      ref.invalidate(myLoadsProvider);
      ref.invalidate(tripsProvider('shipper'));
      showSuccess(context, l.bidAccepted);
    } catch (error) {
      if (mounted) showApiError(context, error);
    } finally {
      if (mounted) setState(() => _accepting = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final lc = Localizations.localeOf(context).languageCode;
    final bids = ref.watch(loadBidsProvider(widget.load.id));

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: 28),
        Text(l.bidsTitle,
            style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600)),
        const SizedBox(height: 12),
        bids.when(
          loading: () => const SkeletonList(count: 2, height: 88, nested: true),
          error: (error, _) => ErrorView(
            error: error,
            onRetry: () => ref.invalidate(loadBidsProvider(widget.load.id)),
          ),
          data: (items) => items.isEmpty
              ? Padding(
                  padding: const EdgeInsets.symmetric(vertical: 24),
                  child: Center(
                    child: Text(l.bidsEmpty,
                        style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
                  ),
                )
              : Column(
                  children: [
                    for (final bid in items)
                      Container(
                        margin: const EdgeInsets.only(bottom: 12),
                        padding: const EdgeInsets.all(14),
                        decoration: BoxDecoration(
                          color: AppTheme.surface,
                          borderRadius: BorderRadius.circular(14),
                          border: Border.all(
                            color: bid.status == 'ACCEPTED'
                                ? AppTheme.accent
                                : AppTheme.surfaceHigh,
                          ),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Expanded(
                                  child: Text(bid.carrierName,
                                      style: const TextStyle(
                                          fontSize: 15, fontWeight: FontWeight.w600)),
                                ),
                                StatusPill(
                                  label: switch (bid.status) {
                                    'ACCEPTED' => l.bidStatusACCEPTED,
                                    'REJECTED' => l.bidStatusREJECTED,
                                    _ => l.bidStatusPENDING,
                                  },
                                  tone: switch (bid.status) {
                                    'ACCEPTED' => StatusTone.positive,
                                    'REJECTED' => StatusTone.negative,
                                    _ => StatusTone.warning,
                                  },
                                ),
                              ],
                            ),
                            const SizedBox(height: 4),
                            Text(
                              [
                                if (bid.makeModel != null &&
                                    bid.makeModel!.isNotEmpty)
                                  bid.makeModel!,
                                bid.plateNumber,
                                Labels.vehicleType(context, bid.vType),
                                if (bid.capacityKg != null)
                                  Fmt.kg(bid.capacityKg!, locale: lc),
                                '★ ${bid.carrierRating.toStringAsFixed(1)}',
                              ].join(' · '),
                              style: const TextStyle(
                                  color: AppTheme.muted, fontSize: 12),
                            ),
                            if (bid.createdAt != null)
                              Padding(
                                padding: const EdgeInsets.only(top: 2),
                                child: Text(
                                  Fmt.dateTime(bid.createdAt),
                                  style: const TextStyle(
                                      color: AppTheme.muted, fontSize: 11),
                                ),
                              ),
                            if (bid.message != null && bid.message!.isNotEmpty) ...[
                              const SizedBox(height: 6),
                              Text(bid.message!,
                                  style: const TextStyle(fontSize: 12)),
                            ],
                            const SizedBox(height: 10),
                            Row(
                              children: [
                                Text(
                                  Fmt.uzs(bid.amountUzs, locale: lc),
                                  style: const TextStyle(
                                    fontSize: 16,
                                    fontWeight: FontWeight.w700,
                                    color: AppTheme.accent,
                                    fontFeatures: [FontFeature.tabularFigures()],
                                  ),
                                ),
                                const Spacer(),
                                if (bid.isPending && widget.load.status == 'OPEN')
                                  FilledButton(
                                    // Every row is disabled while one is in
                                    // flight: two accepts would race the
                                    // server's single transaction.
                                    onPressed: _accepting != null
                                        ? null
                                        : () => _accept(bid),
                                    style: FilledButton.styleFrom(
                                      minimumSize: const Size(120, 40),
                                    ),
                                    child: _accepting == bid.id
                                        ? const SizedBox(
                                            height: 18,
                                            width: 18,
                                            child: CircularProgressIndicator(
                                                strokeWidth: 2))
                                        : Text(l.bidAccept),
                                  ),
                              ],
                            ),
                          ],
                        ),
                      ),
                  ],
                ),
        ),
      ],
    );
  }
}

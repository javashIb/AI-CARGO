import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/data/repositories.dart';
import '../../core/labels.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';
import '../shell/home_shell.dart';
import 'listing_card.dart';

/// Available trucks. Public, like the cargo list.
///
/// `embedded` drops the back button when the screen sits inside the tab bar
/// rather than being pushed — a back arrow that pops nothing is a dead control.
class ListingsScreen extends ConsumerStatefulWidget {
  const ListingsScreen({super.key, this.embedded = false});

  final bool embedded;

  @override
  ConsumerState<ListingsScreen> createState() => _ListingsScreenState();
}

class _ListingsScreenState extends ConsumerState<ListingsScreen> {
  bool _mineOnly = false;
  final _searchController = TextEditingController();
  Timer? _debounce;

  @override
  void dispose() {
    _debounce?.cancel();
    _searchController.dispose();
    super.dispose();
  }

  /// Debounced, like the cargo market: a request per keystroke is a request
  /// per character over a mobile connection, and late responses would arrive
  /// out of order and make the list flicker.
  void _onSearchChanged(String value) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 400), () {
      final text = value.trim();
      ref.read(listingQueryProvider.notifier).update(
            (query) => query.copyWith(q: text, clearQ: text.isEmpty),
          );
    });
  }

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final auth = ref.watch(authProvider);
    final listings = ref.watch(listingsProvider(_mineOnly));
    final isDriver = auth.user?.hasRole('CARRIER') ?? false;

    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: !widget.embedded,
        title: Text(l.listingsTitle),
        actions: [
          IconButton(
            onPressed: () => showModalBottomSheet<void>(
              context: context,
              isScrollControlled: true,
              backgroundColor: AppTheme.background,
              shape: const RoundedRectangleBorder(
                borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
              ),
              builder: (_) => const _TruckFilterSheet(),
            ),
            icon: Badge(
              isLabelVisible: ref.watch(listingQueryProvider).activeCount > 0,
              label: Text('${ref.watch(listingQueryProvider).activeCount}'),
              child: const Icon(Icons.tune),
            ),
          ),
        ],
        bottom: isDriver
            ? PreferredSize(
                preferredSize: const Size.fromHeight(46),
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
                  child: SegmentedButton<bool>(
                    segments: [
                      ButtonSegment(value: false, label: Text(l.listingsTitle)),
                      ButtonSegment(value: true, label: Text(l.profileMyVehicles)),
                    ],
                    selected: {_mineOnly},
                    onSelectionChanged: (value) =>
                        setState(() => _mineOnly = value.first),
                  ),
                ),
              )
            : null,
      ),
      floatingActionButton: isDriver
          ? FloatingActionButton.extended(
              onPressed: () => context.push('/listings/new'),
              icon: const Icon(Icons.add),
              label: Text(l.listingPublish),
            )
          : null,
      body: Column(
        children: [
          if (!widget.embedded || !auth.isAuthenticated) const SignUpPrompt(),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
            child: TextField(
              controller: _searchController,
              onChanged: (value) {
                _onSearchChanged(value);
                setState(() {});
              },
              decoration: InputDecoration(
                hintText: l.searchTrucksHint,
                prefixIcon: const Icon(Icons.search, size: 20),
                suffixIcon: _searchController.text.isEmpty
                    ? null
                    : IconButton(
                        icon: const Icon(Icons.close, size: 18),
                        onPressed: () {
                          _searchController.clear();
                          _onSearchChanged('');
                          setState(() {});
                        },
                      ),
              ),
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              onRefresh: () async => ref.invalidate(listingsProvider(_mineOnly)),
              child: listings.when(
                loading: () => const SkeletonList(),
                error: (error, _) => ErrorView(
                  error: error,
                  onRetry: () => ref.invalidate(listingsProvider(_mineOnly)),
                ),
                data: (items) => items.isEmpty
                    ? EmptyView(
                        icon: Icons.local_shipping_outlined,
                        message: l.emptyGeneric,
                        action: ref.watch(listingQueryProvider).activeCount > 0
                            // A filtered-empty market is not the same as an
                            // empty one; offer the way back rather than a
                            // dead end.
                            ? TextButton(
                                onPressed: () => ref
                                    .read(listingQueryProvider.notifier)
                                    .state = const ListingQuery(),
                                child: Text(l.actionReset),
                              )
                            : (isDriver && _mineOnly
                                ? FilledButton(
                                    onPressed: () => context.push('/listings/new'),
                                    child: Text(l.listingPublish),
                                  )
                                : null),
                      )
                    : ListView.separated(
                        padding: const EdgeInsets.fromLTRB(16, 12, 16, 96),
                        itemCount: items.length,
                        separatorBuilder: (_, __) => const SizedBox(height: 12),
                        itemBuilder: (_, index) => ListingCard(
                          listing: items[index],
                          onCancel: _mineOnly
                              ? () async {
                                  try {
                                    await ref
                                        .read(listingsRepositoryProvider)
                                        .cancel(items[index].id);
                                    ref.invalidate(listingsProvider(true));
                                  } catch (error) {
                                    if (context.mounted) showApiError(context, error);
                                  }
                                }
                              : null,
                        ),
                      ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}


/// Filters for the truck market, wired to the same query parameters the API
/// already supports — origin, destination, body type and free capacity.
class _TruckFilterSheet extends ConsumerStatefulWidget {
  const _TruckFilterSheet();

  @override
  ConsumerState<_TruckFilterSheet> createState() => _TruckFilterSheetState();
}

class _TruckFilterSheetState extends ConsumerState<_TruckFilterSheet> {
  late ListingQuery _draft = ref.read(listingQueryProvider);

  void _set({
    String? origin,
    String? dest,
    String? vType,
    int? minCapacity,
    bool clearOrigin = false,
    bool clearDest = false,
    bool clearType = false,
  }) {
    setState(() {
      _draft = ListingQuery(
        originCity: clearOrigin ? null : (origin ?? _draft.originCity),
        destCity: clearDest ? null : (dest ?? _draft.destCity),
        vType: clearType ? null : (vType ?? _draft.vType),
        minCapacityKg: minCapacity ?? _draft.minCapacityKg,
        sort: _draft.sort,
        mine: _draft.mine,
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);

    return Padding(
      padding: EdgeInsets.only(
        left: 20,
        right: 20,
        top: 20,
        bottom: MediaQuery.of(context).viewInsets.bottom + 20,
      ),
      child: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          mainAxisSize: MainAxisSize.min,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(l.filterTitle,
                    style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
                TextButton(
                  onPressed: () => setState(() => _draft = const ListingQuery()),
                  child: Text(l.actionReset),
                ),
              ],
            ),
            const SizedBox(height: 16),
            DropdownButtonFormField<String?>(
              initialValue: _draft.originCity,
              isExpanded: true,
              dropdownColor: AppTheme.surface,
              decoration: InputDecoration(labelText: l.filterFrom),
              items: [
                const DropdownMenuItem<String?>(value: null, child: Text('—')),
                for (final c in uzCities.keys)
                  DropdownMenuItem<String?>(value: c, child: Text(c)),
              ],
              onChanged: (v) => _set(origin: v, clearOrigin: v == null),
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String?>(
              initialValue: _draft.destCity,
              isExpanded: true,
              dropdownColor: AppTheme.surface,
              decoration: InputDecoration(labelText: l.filterTo),
              items: [
                const DropdownMenuItem<String?>(value: null, child: Text('—')),
                for (final c in uzCities.keys)
                  DropdownMenuItem<String?>(value: c, child: Text(c)),
              ],
              onChanged: (v) => _set(dest: v, clearDest: v == null),
            ),
            const SizedBox(height: 12),
            TextFormField(
              initialValue: _draft.minCapacityKg?.toString(),
              keyboardType: TextInputType.number,
              decoration: InputDecoration(labelText: l.filterMinCapacity),
              onChanged: (v) => _draft = ListingQuery(
                originCity: _draft.originCity,
                destCity: _draft.destCity,
                vType: _draft.vType,
                minCapacityKg: int.tryParse(v),
                sort: _draft.sort,
                mine: _draft.mine,
              ),
            ),
            const SizedBox(height: 16),
            Text(l.filterVehicleType,
                style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final type in Labels.vehicleTypes.take(8))
                  ChoiceChip(
                    label: Text(Labels.vehicleType(context, type)),
                    selected: _draft.vType == type,
                    onSelected: (on) =>
                        _set(vType: on ? type : null, clearType: !on),
                  ),
              ],
            ),
            const SizedBox(height: 20),
            Text(l.sortTitle,
                style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final e in {
                  'soonest': l.sortPickupSoonest,
                  // The API sorts free_capacity_kg DESC. This chip carried the
                  // *filter's* label — "minimum capacity" — so it read as the
                  // opposite of what it does, and duplicated the field above.
                  'capacity': l.sortCapacityDesc,
                  'price': l.sortBudgetAsc,
                  'newest': l.sortNewest,
                }.entries)
                  ChoiceChip(
                    label: Text(e.value),
                    selected: _draft.sort == e.key,
                    onSelected: (_) =>
                        setState(() => _draft = _draft.copyWith(sort: e.key)),
                  ),
              ],
            ),
            const SizedBox(height: 24),
            FilledButton(
              onPressed: () {
                ref.read(listingQueryProvider.notifier).state = _draft;
                Navigator.of(context).pop();
              },
              child: Text(l.actionApply),
            ),
          ],
        ),
      ),
    );
  }
}

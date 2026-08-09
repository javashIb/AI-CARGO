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
import 'load_card.dart';

/// Browse and search cargo. Works signed out.
class LoadsScreen extends ConsumerStatefulWidget {
  const LoadsScreen({super.key});

  @override
  ConsumerState<LoadsScreen> createState() => _LoadsScreenState();
}

class _LoadsScreenState extends ConsumerState<LoadsScreen> {
  final _searchController = TextEditingController();
  Timer? _debounce;

  @override
  void dispose() {
    _debounce?.cancel();
    _searchController.dispose();
    super.dispose();
  }

  /// Search fires 400 ms after typing stops.
  ///
  /// Per-keystroke requests would be a request per character over a mobile
  /// connection, and the results would flicker as earlier responses arrived
  /// after later ones.
  void _onSearchChanged(String value) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 400), () {
      ref.read(loadQueryProvider.notifier).update(
            (query) => query.copyWith(q: value.trim().isEmpty ? null : value.trim()),
          );
    });
  }

  @override
  Widget build(BuildContext context) {
    final l = L.of(context);
    final loads = ref.watch(loadsProvider);
    final query = ref.watch(loadQueryProvider);

    return Scaffold(
      appBar: AppBar(
        title: Text(l.loadsTitle),
        actions: [
          IconButton(
            onPressed: () => _openFilters(context),
            icon: Badge(
              isLabelVisible: query.activeCount > 0,
              label: Text('${query.activeCount}'),
              child: const Icon(Icons.tune),
            ),
          ),
        ],
      ),
      body: Column(
        children: [
          const SignUpPrompt(),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
            child: TextField(
              controller: _searchController,
              onChanged: _onSearchChanged,
              decoration: InputDecoration(
                hintText: l.searchHint,
                prefixIcon: const Icon(Icons.search, size: 20),
                suffixIcon: _searchController.text.isEmpty
                    ? null
                    : IconButton(
                        icon: const Icon(Icons.close, size: 18),
                        onPressed: () {
                          _searchController.clear();
                          _onSearchChanged('');
                        },
                      ),
              ),
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              onRefresh: () async => ref.invalidate(loadsProvider),
              child: loads.when(
                loading: () => const SkeletonList(),
                error: (error, _) =>
                    ErrorView(error: error, onRetry: () => ref.invalidate(loadsProvider)),
                data: (items) => items.isEmpty
                    ? EmptyView(
                        icon: Icons.search_off,
                        message: l.emptyGeneric,
                        action: query.activeCount > 0
                            ? TextButton(
                                onPressed: () => ref
                                    .read(loadQueryProvider.notifier)
                                    .update((q) => q.copyWith(clearFilters: true)),
                                child: Text(l.actionReset),
                              )
                            : null,
                      )
                    : ListView.separated(
                        padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
                        itemCount: items.length,
                        separatorBuilder: (_, __) => const SizedBox(height: 12),
                        itemBuilder: (_, index) => LoadCard(
                          load: items[index],
                          onTap: () => context.push('/loads/${items[index].id}'),
                        ),
                      ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  void _openFilters(BuildContext context) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: AppTheme.background,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => const _FilterSheet(),
    );
  }
}

class _FilterSheet extends ConsumerStatefulWidget {
  const _FilterSheet();

  @override
  ConsumerState<_FilterSheet> createState() => _FilterSheetState();
}

class _FilterSheetState extends ConsumerState<_FilterSheet> {
  late LoadQuery _draft = ref.read(loadQueryProvider);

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
                  onPressed: () => setState(() => _draft = const LoadQuery()),
                  child: Text(l.actionReset),
                ),
              ],
            ),
            const SizedBox(height: 16),
            _CityPicker(
              label: l.filterFrom,
              value: _draft.pickupCity,
              onChanged: (city) => setState(() => _draft = LoadQuery(
                    status: _draft.status,
                    q: _draft.q,
                    pickupCity: city,
                    dropoffCity: _draft.dropoffCity,
                    minBudgetUzs: _draft.minBudgetUzs,
                    maxWeightKg: _draft.maxWeightKg,
                    vType: _draft.vType,
                    sort: _draft.sort,
                  )),
            ),
            const SizedBox(height: 12),
            _CityPicker(
              label: l.filterTo,
              value: _draft.dropoffCity,
              onChanged: (city) => setState(() => _draft = LoadQuery(
                    status: _draft.status,
                    q: _draft.q,
                    pickupCity: _draft.pickupCity,
                    dropoffCity: city,
                    minBudgetUzs: _draft.minBudgetUzs,
                    maxWeightKg: _draft.maxWeightKg,
                    vType: _draft.vType,
                    sort: _draft.sort,
                  )),
            ),
            const SizedBox(height: 12),
            TextFormField(
              initialValue: _draft.minBudgetUzs?.toString(),
              keyboardType: TextInputType.number,
              decoration: InputDecoration(labelText: l.filterMinPrice),
              onChanged: (value) => _draft = _draft.copyWith(
                minBudgetUzs: int.tryParse(value.replaceAll(' ', '')),
              ),
            ),
            const SizedBox(height: 12),
            TextFormField(
              initialValue: _draft.maxWeightKg?.toString(),
              keyboardType: TextInputType.number,
              decoration: InputDecoration(labelText: l.filterMaxWeight),
              onChanged: (value) =>
                  _draft = _draft.copyWith(maxWeightKg: int.tryParse(value)),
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
                    onSelected: (selected) => setState(
                      () => _draft = LoadQuery(
                        status: _draft.status,
                        q: _draft.q,
                        pickupCity: _draft.pickupCity,
                        dropoffCity: _draft.dropoffCity,
                        minBudgetUzs: _draft.minBudgetUzs,
                        maxWeightKg: _draft.maxWeightKg,
                        vType: selected ? type : null,
                        sort: _draft.sort,
                      ),
                    ),
                  ),
              ],
            ),
            const SizedBox(height: 20),
            Text(l.sortTitle, style: const TextStyle(color: AppTheme.muted, fontSize: 13)),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final entry in {
                  'newest': l.sortNewest,
                  'budget_desc': l.sortBudgetDesc,
                  'budget_asc': l.sortBudgetAsc,
                  'pickup_soonest': l.sortPickupSoonest,
                  'distance': l.sortDistance,
                }.entries)
                  ChoiceChip(
                    label: Text(entry.value),
                    selected: _draft.sort == entry.key,
                    onSelected: (_) =>
                        setState(() => _draft = _draft.copyWith(sort: entry.key)),
                  ),
              ],
            ),
            const SizedBox(height: 24),
            FilledButton(
              onPressed: () {
                ref.read(loadQueryProvider.notifier).state = _draft;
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

/// City picker over the real Uzbek city list. A free-text field here would
/// invite spellings the backend's exact-match filter would silently miss.
class _CityPicker extends StatelessWidget {
  const _CityPicker({required this.label, required this.value, required this.onChanged});

  final String label;
  final String? value;
  final ValueChanged<String?> onChanged;

  @override
  Widget build(BuildContext context) {
    return DropdownButtonFormField<String?>(
      initialValue: value,
      isExpanded: true,
      decoration: InputDecoration(labelText: label),
      dropdownColor: AppTheme.surface,
      items: [
        const DropdownMenuItem<String?>(value: null, child: Text('—')),
        for (final city in uzCities.keys)
          DropdownMenuItem<String?>(value: city, child: Text(city)),
      ],
      onChanged: onChanged,
    );
  }
}

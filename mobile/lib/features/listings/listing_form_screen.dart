import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/labels.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';

/// A driver advertising spare capacity — the return leg that would otherwise
/// be driven empty.
class ListingFormScreen extends ConsumerStatefulWidget {
  const ListingFormScreen({super.key});

  @override
  ConsumerState<ListingFormScreen> createState() => _ListingFormScreenState();
}

class _ListingFormScreenState extends ConsumerState<ListingFormScreen> {
  final _formKey = GlobalKey<FormState>();
  final _capacity = TextEditingController();
  final _volume = TextEditingController();
  final _price = TextEditingController();
  final _note = TextEditingController();

  String? _vehicleId;
  String _originCity = 'Bukhara';
  String? _destCity = 'Tashkent';
  String _currency = 'UZS';
  DateTime _from = DateTime.now().add(const Duration(hours: 6));
  DateTime _until = DateTime.now().add(const Duration(days: 2));
  bool _busy = false;

  @override
  void dispose() {
    for (final c in [_capacity, _volume, _price, _note]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _submit() async {
    final l = L.of(context);
    if (!_formKey.currentState!.validate() || _vehicleId == null) return;

    final origin = uzCities[_originCity]!;
    final dest = _destCity == null ? null : uzCities[_destCity!];

    setState(() => _busy = true);
    try {
      await ref.read(listingsRepositoryProvider).create({
        'vehicle_id': _vehicleId,
        'origin': {'lat': origin.$1, 'lng': origin.$2},
        'origin_city': _originCity,
        if (dest != null) 'dest': {'lat': dest.$1, 'lng': dest.$2},
        if (_destCity != null) 'dest_city': _destCity,
        'available_from': _from.toUtc().toIso8601String(),
        'available_until': _until.toUtc().toIso8601String(),
        'free_capacity_kg': int.parse(_capacity.text),
        'free_volume_m3': double.parse(_volume.text),
        if (_price.text.trim().isNotEmpty)
          'price_per_km': int.parse(_price.text.replaceAll(RegExp(r'\D'), '')),
        'currency': _currency,
        if (_note.text.trim().isNotEmpty) 'note': _note.text.trim(),
      });
      if (!mounted) return;
      ref.invalidate(listingsProvider(true));
      ref.invalidate(listingsProvider(false));
      showSuccess(context, l.listingPublished);
      context.pop();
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

    return Scaffold(
      appBar: AppBar(title: Text(l.listingPublish)),
      body: vehicles.when(
        loading: () => const SkeletonList(count: 3),
        error: (error, _) => ErrorView(
          error: error,
          onRetry: () => ref.invalidate(myVehiclesProvider),
        ),
        data: (list) {
          // Only approved trucks can be advertised. Offering the rest would
          // produce a server rejection the driver cannot act on from here.
          final usable = list
              .where((v) => v.verificationStatus.canBid)
              .toList();
          if (usable.isEmpty) {
            return EmptyView(
              icon: Icons.local_shipping_outlined,
              message: l.driverNoVehicle,
              action: FilledButton(
                onPressed: () => context.push('/vehicles/new'),
                child: Text(l.driverAddVehicle),
              ),
            );
          }
          _vehicleId ??= usable.first.id;

          return Form(
            key: _formKey,
            child: ListView(
              padding: const EdgeInsets.all(16),
              children: [
                DropdownButtonFormField<String>(
                  initialValue: _vehicleId,
                  isExpanded: true,
                  dropdownColor: AppTheme.surface,
                  decoration: InputDecoration(labelText: l.vehicleTitle),
                  items: [
                    for (final v in usable)
                      DropdownMenuItem(value: v.id, child: Text(v.pickerLabel)),
                  ],
                  onChanged: (value) => setState(() => _vehicleId = value),
                ),
                const SizedBox(height: 16),
                DropdownButtonFormField<String>(
                  initialValue: _originCity,
                  isExpanded: true,
                  dropdownColor: AppTheme.surface,
                  decoration: InputDecoration(labelText: l.listingFrom),
                  items: [
                    for (final city in uzCities.keys)
                      DropdownMenuItem(value: city, child: Text(city)),
                  ],
                  onChanged: (v) => setState(() => _originCity = v!),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String?>(
                  initialValue: _destCity,
                  isExpanded: true,
                  dropdownColor: AppTheme.surface,
                  decoration: InputDecoration(labelText: l.listingTo),
                  items: [
                    // Flexible drivers leave this empty — a weaker signal than a
                    // fixed lane, but far better than not listing at all.
                    DropdownMenuItem<String?>(
                      value: null,
                      child: Text(l.listingAnyDestination),
                    ),
                    for (final city in uzCities.keys)
                      DropdownMenuItem<String?>(value: city, child: Text(city)),
                  ],
                  onChanged: (v) => setState(() => _destCity = v),
                ),
                const SizedBox(height: 16),
                _DateField(
                  label: l.listingAvailableFrom,
                  value: _from,
                  onChanged: (d) => setState(() => _from = d),
                ),
                _DateField(
                  label: l.listingAvailableUntil,
                  value: _until,
                  onChanged: (d) => setState(() => _until = d),
                ),
                const SizedBox(height: 4),
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        controller: _capacity,
                        keyboardType: TextInputType.number,
                        decoration: InputDecoration(
                          labelText: l.listingFreeCapacity,
                        ),
                        validator: (v) => (int.tryParse(v ?? '') ?? 0) <= 0
                            ? l.validationPositive
                            : null,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: TextFormField(
                        controller: _volume,
                        keyboardType: const TextInputType.numberWithOptions(
                          decimal: true,
                        ),
                        decoration: InputDecoration(
                          labelText: l.listingFreeVolume,
                        ),
                        validator: (v) => (double.tryParse(v ?? '') ?? 0) <= 0
                            ? l.validationPositive
                            : null,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      flex: 2,
                      child: TextFormField(
                        controller: _price,
                        keyboardType: TextInputType.number,
                        decoration: InputDecoration(
                          labelText: l.listingPricePerKm,
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        initialValue: _currency,
                        dropdownColor: AppTheme.surface,
                        decoration: InputDecoration(labelText: l.currencyLabel),
                        items: const [
                          DropdownMenuItem(value: 'UZS', child: Text('UZS')),
                          DropdownMenuItem(value: 'USD', child: Text('USD')),
                        ],
                        onChanged: (v) => setState(() => _currency = v!),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _note,
                  maxLines: 2,
                  decoration: InputDecoration(labelText: l.listingNote),
                ),
                const SizedBox(height: 28),
                FilledButton(
                  onPressed: _busy ? null : _submit,
                  child: _busy
                      ? const SizedBox(
                          height: 20,
                          width: 20,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : Text(l.actionSubmit),
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}

class _DateField extends StatelessWidget {
  const _DateField({
    required this.label,
    required this.value,
    required this.onChanged,
  });

  final String label;
  final DateTime value;
  final ValueChanged<DateTime> onChanged;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: InkWell(
        onTap: () async {
          final date = await showDatePicker(
            context: context,
            initialDate: value,
            firstDate: DateTime.now(),
            lastDate: DateTime.now().add(const Duration(days: 60)),
          );
          if (date == null) return;
          onChanged(
            DateTime(date.year, date.month, date.day, value.hour, value.minute),
          );
        },
        borderRadius: BorderRadius.circular(12),
        child: InputDecorator(
          decoration: InputDecoration(labelText: label),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                '${value.day.toString().padLeft(2, '0')}.'
                '${value.month.toString().padLeft(2, '0')}.${value.year}',
              ),
              const Icon(
                Icons.calendar_today_outlined,
                size: 16,
                color: AppTheme.muted,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

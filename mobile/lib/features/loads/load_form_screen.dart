import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/labels.dart';
import '../../core/models/models.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';

/// Post a load, or correct one already posted.
///
/// One form for both: the fields, validators and pickers are identical, and a
/// second screen would be the same code drifting apart. Passing [load] turns
/// it into an edit — prefilled, PATCHing instead of POSTing.
///
/// Cities are picked from the real list rather than typed, because the
/// coordinates come from the selection — a free-text city would leave the
/// backend unable to compute route_km, which every match depends on.
class LoadFormScreen extends ConsumerStatefulWidget {
  const LoadFormScreen({super.key, this.load});

  /// The load being corrected, or null when posting a new one.
  final CargoLoad? load;

  bool get isEditing => load != null;

  @override
  ConsumerState<LoadFormScreen> createState() => _LoadFormScreenState();
}

class _LoadFormScreenState extends ConsumerState<LoadFormScreen> {
  final _formKey = GlobalKey<FormState>();
  final _title = TextEditingController();
  final _weight = TextEditingController();
  final _volume = TextEditingController();
  final _pickupAddress = TextEditingController();
  final _dropoffAddress = TextEditingController();
  final _budgetMin = TextEditingController();
  final _budgetMax = TextEditingController();

  String _pickupCity = 'Tashkent';
  String _dropoffCity = 'Bukhara';
  String _cargoType = 'GENERAL';
  String _currency = 'UZS';
  PaymentType _paymentType = PaymentType.cash;

  /// Empty means any trailer will do — the same convention the
  /// backend uses for allowed_v_types.
  final Set<String> _bodyTypes = {};
  DateTime _pickupFrom = DateTime.now().add(const Duration(hours: 12));
  DateTime _pickupUntil = DateTime.now().add(const Duration(hours: 30));
  DateTime _deliverBy = DateTime.now().add(const Duration(days: 3));
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    final load = widget.load;
    if (load == null) return;

    _title.text = load.title;
    _weight.text = '${load.weightKg}';
    _volume.text = load.volumeM3.toString();
    _pickupAddress.text = load.pickupAddress ?? '';
    _dropoffAddress.text = load.dropoffAddress ?? '';
    // The figures the shipper typed, not the so'm the server derived: showing
    // 12 650 000 to someone who entered $1,000 would be a different load.
    _budgetMin.text = load.budgetMinEntered.round().toString();
    _budgetMax.text = load.budgetMaxEntered.round().toString();

    // A city the app does not know cannot be turned back into coordinates, so
    // fall back rather than crash the dropdown on an unrecognised value.
    _pickupCity =
        uzCities.containsKey(load.pickupCity) ? load.pickupCity : _pickupCity;
    _dropoffCity =
        uzCities.containsKey(load.dropoffCity) ? load.dropoffCity : _dropoffCity;
    _cargoType = load.cargoType;
    _currency = load.currency;
    _paymentType = load.paymentType;
    _bodyTypes.addAll(load.allowedVTypes);
    _pickupFrom = load.pickupFrom ?? _pickupFrom;
    _pickupUntil = load.pickupUntil ?? _pickupUntil;
    _deliverBy = load.deliverBy ?? _deliverBy;
  }

  @override
  void dispose() {
    for (final controller in [
      _title,
      _weight,
      _volume,
      _pickupAddress,
      _dropoffAddress,
      _budgetMin,
      _budgetMax,
    ]) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> _submit() async {
    final l = L.of(context);
    if (!_formKey.currentState!.validate()) return;
    if (_pickupCity == _dropoffCity) {
      showApiError(context, l.errorGeneric);
      return;
    }

    final pickup = uzCities[_pickupCity]!;
    final dropoff = uzCities[_dropoffCity]!;

    setState(() => _busy = true);
    try {
      final body = {
        'title': _title.text.trim(),
        'c_type': _cargoType,
        'payment_type': _paymentType.wire,
        'allowed_v_types': _bodyTypes.toList(),
        'weight_kg': int.parse(_weight.text),
        'volume_m3': double.parse(_volume.text),
        'pickup': {'lat': pickup.$1, 'lng': pickup.$2},
        'pickup_address': _pickupAddress.text.trim(),
        'pickup_city': _pickupCity,
        'dropoff': {'lat': dropoff.$1, 'lng': dropoff.$2},
        'dropoff_address': _dropoffAddress.text.trim(),
        'dropoff_city': _dropoffCity,
        'pickup_from': _pickupFrom.toUtc().toIso8601String(),
        'pickup_until': _pickupUntil.toUtc().toIso8601String(),
        'deliver_by': _deliverBy.toUtc().toIso8601String(),
        // Sent as the typed amount plus its currency, never as budget_*_uzs:
        // the server owns the rate, and posting the raw figure into the so'm
        // field stored \$1,000 as 1,000 so'm.
        'budget_min': int.parse(_budgetMin.text.replaceAll(RegExp(r'\D'), '')),
        'budget_max': int.parse(_budgetMax.text.replaceAll(RegExp(r'\D'), '')),
        'currency': _currency,
      };

      final repository = ref.read(loadsRepositoryProvider);
      final editing = widget.load;
      if (editing != null) {
        await repository.update(editing.id, body);
      } else {
        await repository.create(body);
      }

      if (!mounted) return;
      ref.invalidate(myLoadsProvider);
      ref.invalidate(loadsProvider);
      if (editing != null) {
        // The detail screen the user came from is showing the old values.
        ref.invalidate(loadDetailProvider(editing.id));
        ref.invalidate(loadMatchesProvider(editing.id));
      }
      showSuccess(context, editing != null ? l.loadUpdated : l.loadPosted);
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

    return Scaffold(
      appBar: AppBar(title: Text(widget.isEditing ? l.loadEdit : l.loadPost)),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextFormField(
              controller: _title,
              decoration: InputDecoration(labelText: l.loadTitleLabel),
              validator: (v) => (v == null || v.trim().length < 3)
                  ? l.validationRequired
                  : null,
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: _cargoType,
              isExpanded: true,
              dropdownColor: AppTheme.surface,
              decoration: InputDecoration(labelText: l.loadCargoType),
              items: [
                for (final type in Labels.cargoTypes)
                  DropdownMenuItem(
                    value: type,
                    child: Text(Labels.cargoType(context, type)),
                  ),
              ],
              onChanged: (v) => setState(() => _cargoType = v!),
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: _weight,
                    keyboardType: TextInputType.number,
                    decoration: InputDecoration(labelText: l.loadWeight),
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
                    decoration: InputDecoration(labelText: l.loadVolume),
                    validator: (v) => (double.tryParse(v ?? '') ?? 0) <= 0
                        ? l.validationPositive
                        : null,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<PaymentType>(
              initialValue: _paymentType,
              isExpanded: true,
              dropdownColor: AppTheme.surface,
              decoration: InputDecoration(labelText: l.loadPaymentType),
              items: [
                for (final type in PaymentType.values)
                  DropdownMenuItem(
                    value: type,
                    child: Text(Labels.payment(context, type)),
                  ),
              ],
              onChanged: (v) => setState(() => _paymentType = v!),
            ),
            const SizedBox(height: 16),
            Text(
              l.loadBodyType,
              style: const TextStyle(color: AppTheme.muted, fontSize: 13),
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                // Nothing selected is the "any trailer" case, so it needs no
                // chip of its own — the hint below says so instead.
                for (final type in Labels.vehicleTypes.take(8))
                  FilterChip(
                    label: Text(Labels.vehicleType(context, type)),
                    selected: _bodyTypes.contains(type),
                    onSelected: (on) => setState(
                      () => on ? _bodyTypes.add(type) : _bodyTypes.remove(type),
                    ),
                  ),
              ],
            ),
            if (_bodyTypes.isEmpty) ...[
              const SizedBox(height: 6),
              Text(
                l.loadBodyAny,
                style: const TextStyle(color: AppTheme.muted, fontSize: 11),
              ),
            ],
            const SizedBox(height: 20),
            _CitySelect(
              label: l.loadPickupCity,
              value: _pickupCity,
              onChanged: (v) => setState(() => _pickupCity = v),
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _pickupAddress,
              decoration: InputDecoration(labelText: l.loadPickupAddress),
              validator: (v) => (v == null || v.trim().length < 3)
                  ? l.validationRequired
                  : null,
            ),
            const SizedBox(height: 12),
            _CitySelect(
              label: l.loadDropoffCity,
              value: _dropoffCity,
              onChanged: (v) => setState(() => _dropoffCity = v),
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _dropoffAddress,
              decoration: InputDecoration(labelText: l.loadDropoffAddress),
              validator: (v) => (v == null || v.trim().length < 3)
                  ? l.validationRequired
                  : null,
            ),
            const SizedBox(height: 20),
            _DateField(
              label: l.loadPickupFrom,
              value: _pickupFrom,
              onChanged: (d) => setState(() => _pickupFrom = d),
            ),
            _DateField(
              label: l.loadPickupUntil,
              value: _pickupUntil,
              onChanged: (d) => setState(() => _pickupUntil = d),
            ),
            _DateField(
              label: l.loadDeliverBy,
              value: _deliverBy,
              onChanged: (d) => setState(() => _deliverBy = d),
            ),
            const SizedBox(height: 20),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: _budgetMin,
                    keyboardType: TextInputType.number,
                    decoration: InputDecoration(labelText: l.loadBudgetMin),
                    validator: (v) => (int.tryParse(v ?? '') ?? 0) <= 0
                        ? l.validationPositive
                        : null,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: TextFormField(
                    controller: _budgetMax,
                    keyboardType: TextInputType.number,
                    decoration: InputDecoration(labelText: l.loadBudgetMax),
                    validator: (v) => (int.tryParse(v ?? '') ?? 0) <= 0
                        ? l.validationPositive
                        : null,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: _currency,
              dropdownColor: AppTheme.surface,
              decoration: InputDecoration(labelText: l.currencyLabel),
              items: const [
                DropdownMenuItem(value: 'UZS', child: Text('UZS')),
                DropdownMenuItem(value: 'USD', child: Text('USD')),
              ],
              onChanged: (v) => setState(() => _currency = v!),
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
                  // "Submit" is for a new posting; correcting one already in
                  // the market is a save.
                  : Text(widget.isEditing ? l.actionSave : l.actionSubmit),
            ),
          ],
        ),
      ),
    );
  }
}

class _CitySelect extends StatelessWidget {
  const _CitySelect({
    required this.label,
    required this.value,
    required this.onChanged,
  });

  final String label;
  final String value;
  final ValueChanged<String> onChanged;

  @override
  Widget build(BuildContext context) {
    return DropdownButtonFormField<String>(
      initialValue: value,
      isExpanded: true,
      dropdownColor: AppTheme.surface,
      decoration: InputDecoration(labelText: label),
      items: [
        for (final city in uzCities.keys)
          DropdownMenuItem(value: city, child: Text(city)),
      ],
      onChanged: (v) => onChanged(v!),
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
            lastDate: DateTime.now().add(const Duration(days: 120)),
          );
          if (date == null || !context.mounted) return;
          final time = await showTimePicker(
            context: context,
            initialTime: TimeOfDay.fromDateTime(value),
          );
          onChanged(
            DateTime(
              date.year,
              date.month,
              date.day,
              time?.hour ?? value.hour,
              time?.minute ?? value.minute,
            ),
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
                '${value.month.toString().padLeft(2, '0')} '
                '${value.hour.toString().padLeft(2, '0')}:'
                '${value.minute.toString().padLeft(2, '0')}',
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

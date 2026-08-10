import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/labels.dart';
import '../../core/providers.dart';
import '../../core/theme/app_theme.dart';
import '../../l10n/app_localizations.dart';
import '../../shared/widgets.dart';

/// Register a truck.
///
/// Registration and verification are separate steps on purpose: the truck
/// exists in the system as soon as this form is saved, and only then can
/// documents be attached to it. Asking for photos in the same flow would mean a
/// driver with a poor connection loses the typed details when an upload fails.
class VehicleFormScreen extends ConsumerStatefulWidget {
  const VehicleFormScreen({super.key});

  @override
  ConsumerState<VehicleFormScreen> createState() => _VehicleFormScreenState();
}

class _VehicleFormScreenState extends ConsumerState<VehicleFormScreen> {
  final _formKey = GlobalKey<FormState>();
  final _plate = TextEditingController();
  final _make = TextEditingController();
  final _model = TextEditingController();
  final _year = TextEditingController();
  final _capacity = TextEditingController();
  final _volume = TextEditingController();
  final _trailerType = TextEditingController();

  String _vType = 'TENT';
  String _homeCity = 'Tashkent';
  bool _hasTrailer = false;
  bool _busy = false;

  @override
  void dispose() {
    for (final c in [
      _plate,
      _make,
      _model,
      _year,
      _capacity,
      _volume,
      _trailerType,
    ]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _submit() async {
    final l = L.of(context);
    if (!_formKey.currentState!.validate()) return;

    final home = uzCities[_homeCity]!;
    setState(() => _busy = true);
    try {
      await ref.read(vehiclesRepositoryProvider).create({
        'plate_number': _plate.text.trim(),
        'make': _make.text.trim().isEmpty ? null : _make.text.trim(),
        'model': _model.text.trim().isEmpty ? null : _model.text.trim(),
        'production_year': int.tryParse(_year.text),
        'has_trailer': _hasTrailer,
        'trailer_type': _hasTrailer && _trailerType.text.trim().isNotEmpty
            ? _trailerType.text.trim()
            : null,
        'v_type': _vType,
        'capacity_kg': int.parse(_capacity.text),
        'volume_m3': double.parse(_volume.text),
        'home_base': {'lat': home.$1, 'lng': home.$2},
      });
      if (!mounted) return;
      ref.invalidate(myVehiclesProvider);
      ref.invalidate(verificationProvider);
      showSuccess(context, l.vehicleSaved);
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
      appBar: AppBar(title: Text(l.vehicleAdd)),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            TextFormField(
              controller: _plate,
              textCapitalization: TextCapitalization.characters,
              decoration: InputDecoration(
                labelText: l.vehiclePlate,
                hintText: l.vehiclePlateHint,
              ),
              validator: (v) => (v == null || v.trim().length < 3)
                  ? l.validationRequired
                  : null,
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: _make,
                    decoration: InputDecoration(labelText: l.vehicleMake),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: TextFormField(
                    controller: _model,
                    decoration: InputDecoration(labelText: l.vehicleModel),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _year,
              keyboardType: TextInputType.number,
              decoration: InputDecoration(labelText: l.vehicleYear),
              validator: (v) {
                if (v == null || v.trim().isEmpty) return null;
                final year = int.tryParse(v);
                // Matches the CHECK constraint on the column, so an impossible
                // year is caught here rather than as a database error.
                if (year == null || year < 1950 || year > 2100) {
                  return l.validationYear;
                }
                return null;
              },
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: _vType,
              isExpanded: true,
              dropdownColor: AppTheme.surface,
              decoration: InputDecoration(labelText: l.vehicleType),
              items: [
                for (final type in Labels.vehicleTypes)
                  DropdownMenuItem(
                    value: type,
                    child: Text(Labels.vehicleType(context, type)),
                  ),
              ],
              onChanged: (v) => setState(() => _vType = v!),
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: TextFormField(
                    controller: _capacity,
                    keyboardType: TextInputType.number,
                    decoration: InputDecoration(labelText: l.vehicleCapacity),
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
                    decoration: InputDecoration(labelText: l.vehicleVolume),
                    validator: (v) => (double.tryParse(v ?? '') ?? 0) <= 0
                        ? l.validationPositive
                        : null,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              value: _hasTrailer,
              onChanged: (value) => setState(() => _hasTrailer = value),
              title: Text(l.vehicleHasTrailer),
              activeThumbColor: AppTheme.accent,
            ),
            if (_hasTrailer)
              TextFormField(
                controller: _trailerType,
                decoration: InputDecoration(labelText: l.vehicleTrailerType),
              ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: _homeCity,
              isExpanded: true,
              dropdownColor: AppTheme.surface,
              decoration: InputDecoration(labelText: l.vehicleHomeBase),
              items: [
                for (final city in uzCities.keys)
                  DropdownMenuItem(value: city, child: Text(city)),
              ],
              onChanged: (v) => setState(() => _homeCity = v!),
            ),
            const SizedBox(height: 8),
            Text(
              // Explains *why* the field matters — it is what makes backhaul
              // detection possible, and so what earns the driver the return-leg
              // jobs. Repeating the field's own label here said nothing.
              l.vehicleHomeBaseHint,
              style: const TextStyle(color: AppTheme.muted, fontSize: 11),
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
                  : Text(l.actionSave),
            ),
          ],
        ),
      ),
    );
  }
}

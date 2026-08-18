// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class LEn extends L {
  LEn([String locale = 'en']) : super(locale);

  @override
  String get appName => 'AI-CARGO';

  @override
  String get tagline =>
      'Uzbekistan\'s trucks drive 40% of their kilometres empty. We fix that with AI.';

  @override
  String get actionContinue => 'Continue';

  @override
  String get actionCancel => 'Cancel';

  @override
  String get actionSave => 'Save';

  @override
  String get actionRetry => 'Retry';

  @override
  String get actionSubmit => 'Submit';

  @override
  String get actionDelete => 'Delete';

  @override
  String get actionClose => 'Close';

  @override
  String get actionApply => 'Apply';

  @override
  String get actionReset => 'Reset';

  @override
  String get actionSignIn => 'Sign in';

  @override
  String get actionSignOut => 'Sign out';

  @override
  String get actionSkip => 'Skip';

  @override
  String get loading => 'Loading…';

  @override
  String get errorGeneric => 'Something went wrong';

  @override
  String get errorNetwork => 'No internet connection. Check your network.';

  @override
  String get errorTimeout => 'The server did not respond. Try again.';

  @override
  String get errorServer => 'Server error. Try again shortly.';

  @override
  String get errorNotFound => 'Not found';

  @override
  String get errorNotYours => 'This does not belong to you';

  @override
  String get errorForbidden => 'You do not have permission for this';

  @override
  String get errorSessionExpired => 'Session expired. Sign in again.';

  @override
  String get errorAccountInactive => 'Account is blocked';

  @override
  String get errorOtpInvalid => 'The code is incorrect';

  @override
  String get errorOtpExpired => 'The code has expired. Request a new one.';

  @override
  String get errorOtpAttempts => 'Too many attempts. Request a new code.';

  @override
  String get errorOtpRateLimited => 'Too many requests. Try again shortly.';

  @override
  String get errorLoadNotOpen => 'This cargo is no longer accepting bids';

  @override
  String get errorBidNotPending => 'This offer has already been handled';

  @override
  String get errorTripTransition => 'The trip cannot move to that status';

  @override
  String get errorDocumentsIncomplete => 'Upload every document first';

  @override
  String get errorAlreadySubmitted => 'Already under review';

  @override
  String get errorDocumentLocked =>
      'Documents cannot be changed while under review';

  @override
  String get errorReasonRequired => 'A reason is required';

  @override
  String get errorBudgetRange => 'Maximum budget cannot be below the minimum';

  @override
  String get errorCapacityExceeds => 'Free capacity exceeds the truck capacity';

  @override
  String get errorWindowInPast => 'The date must be in the future';

  @override
  String get errorFxMissing => 'Exchange rate unavailable. Try again later.';

  @override
  String get errorStorageUnavailable =>
      'Upload is unavailable. Try again later.';

  @override
  String get validationRequired => 'Required';

  @override
  String get validationPositive => 'Enter a number greater than zero';

  @override
  String get validationYear => 'Year must be between 1950 and 2100';

  @override
  String get matchTitle => 'AI matches';

  @override
  String get matchFind => 'Find AI matches';

  @override
  String get matchEmpty => 'No suitable truck found';

  @override
  String matchStats(int count, int ms) {
    return '$count trucks evaluated in $ms ms';
  }

  @override
  String get matchScore => 'Match';

  @override
  String get matchDeadhead => 'Empty km';

  @override
  String get matchTotalKm => 'Total distance';

  @override
  String get matchSuggested => 'Suggested price';

  @override
  String get matchBreakdown => 'How the score is made up';

  @override
  String get matchBackhaul => 'Backhaul';

  @override
  String reasonBackhaulEliminates(String km) {
    return 'Eliminates $km empty km';
  }

  @override
  String get reasonReturningEmpty => 'Already returning empty';

  @override
  String reasonNearby(String km) {
    return '$km km from pickup';
  }

  @override
  String get reasonWithinBudget => 'Within budget';

  @override
  String reasonUnderBudget(String pct) {
    return '$pct% under budget';
  }

  @override
  String get reasonTopRated => 'Top-rated carrier';

  @override
  String reasonUtilization(String pct) {
    return '$pct% truck utilisation';
  }

  @override
  String get reasonExperienced => 'Experienced with this cargo';

  @override
  String reasonArrivesEarly(String h) {
    return 'Arrives ${h}h early';
  }

  @override
  String get reasonMeetsAll => 'Meets every requirement';

  @override
  String get scoreProximity => 'Proximity';

  @override
  String get scoreBackhaul => 'Backhaul';

  @override
  String get scorePriceFit => 'Price fit';

  @override
  String get scoreReliability => 'Reliability';

  @override
  String get scoreCapacityFit => 'Capacity fit';

  @override
  String get scoreCargoAffinity => 'Cargo experience';

  @override
  String get emptyGeneric => 'Nothing here yet';

  @override
  String get onboardingTitle => 'Welcome';

  @override
  String get onboardingSubtitle => 'Matching cargo and trucks with AI';

  @override
  String get introFindWork => 'Find cargo already going your way';

  @override
  String get introBackhaul => 'Stop driving the return leg empty';

  @override
  String get introVerified => 'Every driver\'s documents are checked';

  @override
  String get chooseLanguage => 'Choose your language';

  @override
  String get chooseRole => 'Who are you?';

  @override
  String get roleDriver => 'Driver';

  @override
  String get roleDriverHint => 'I haul cargo';

  @override
  String get roleShipper => 'Shipper';

  @override
  String get roleShipperHint => 'I send cargo';

  @override
  String get roleLogistician => 'Logistician';

  @override
  String get roleLogisticianHint => 'I match cargo and trucks';

  @override
  String get roleGuest => 'Browse as guest';

  @override
  String get roleGuestHint => 'Look around without signing up';

  @override
  String get loginTitle => 'Sign in';

  @override
  String get loginPhoneLabel => 'Phone number';

  @override
  String get loginPhoneHint => '+998 90 123 45 67';

  @override
  String get loginSendCode => 'Send code';

  @override
  String get loginCodeTitle => 'Verification code';

  @override
  String loginCodeSentVia(String phone) {
    return 'Code sent via Telegram to $phone';
  }

  @override
  String get loginTelegramHint => 'The code will arrive in your Telegram app';

  @override
  String get loginCodeLabel => '6-digit code';

  @override
  String get loginVerify => 'Verify';

  @override
  String loginResendIn(int seconds) {
    return 'Resend in ${seconds}s';
  }

  @override
  String get loginResend => 'Resend code';

  @override
  String get loginNoTelegram =>
      'This number has no Telegram account. Use a number with Telegram.';

  @override
  String get loginDemoHint => 'Demo mode: the code is 000000';

  @override
  String get loginInvalidPhone => 'Enter the full phone number';

  @override
  String get loginInvalidCode => 'The code must be 6 digits';

  @override
  String get navHome => 'Home';

  @override
  String get navSearch => 'Search';

  @override
  String get navCargo => 'Cargo';

  @override
  String get navTrucks => 'Trucks';

  @override
  String get navMyLoads => 'My loads';

  @override
  String get navTrips => 'Trips';

  @override
  String get navMap => 'Map';

  @override
  String get navNotifications => 'Notifications';

  @override
  String get navAlerts => 'Alerts';

  @override
  String get navProfile => 'Profile';

  @override
  String get guestBannerTitle => 'You are browsing as a guest';

  @override
  String get guestBannerBody => 'Sign up to place bids and post cargo';

  @override
  String get guestSignUp => 'Sign up';

  @override
  String get driverHomeTitle => 'Find work';

  @override
  String get driverStatsTrips => 'Trips';

  @override
  String get driverStatsRating => 'Rating';

  @override
  String get driverStatsEarned => 'Earned';

  @override
  String get driverNoVehicle => 'Register your truck first';

  @override
  String get driverAddVehicle => 'Add a truck';

  @override
  String get shipperHomeTitle => 'My loads';

  @override
  String get shipperPostLoad => 'Post cargo';

  @override
  String get shipperStatsOpen => 'Open';

  @override
  String get shipperStatsInTransit => 'In transit';

  @override
  String get shipperStatsDelivered => 'Delivered';

  @override
  String get logisticianHomeTitle => 'Market';

  @override
  String get logisticianOpenLoads => 'Open loads';

  @override
  String get logisticianAvailableTrucks => 'Available trucks';

  @override
  String get logisticianEmptyKmSaved => 'Empty km saved';

  @override
  String get verificationTitle => 'Verification';

  @override
  String get verificationStatusDraft => 'Not submitted';

  @override
  String get verificationStatusPending => 'Under review';

  @override
  String get verificationStatusApproved => 'Approved';

  @override
  String get verificationStatusRejected => 'Rejected';

  @override
  String get verificationStatusSuspended => 'Suspended';

  @override
  String get verificationPendingBody =>
      'Your documents are being reviewed. This usually takes one working day.';

  @override
  String get verificationApprovedBody =>
      'You are approved. You can now bid on jobs.';

  @override
  String verificationRejectedBody(String reason) {
    return 'Reason for rejection: $reason';
  }

  @override
  String get verificationSubmit => 'Submit for review';

  @override
  String verificationDocumentsProgress(int uploaded, int total) {
    return '$uploaded of $total documents uploaded';
  }

  @override
  String get verificationMissing => 'Missing documents';

  @override
  String get docVehiclePhoto => 'Vehicle photo';

  @override
  String get docTechPassportFront => 'Tech passport (front)';

  @override
  String get docTechPassportBack => 'Tech passport (back)';

  @override
  String get docDriverLicense => 'Driving licence';

  @override
  String get docOther => 'Other document';

  @override
  String get docUpload => 'Upload';

  @override
  String get docReplace => 'Replace';

  @override
  String get docTakePhoto => 'Take a photo';

  @override
  String get docFromGallery => 'Choose from gallery';

  @override
  String get docUploading => 'Uploading…';

  @override
  String get docTooLarge => 'File is too large';

  @override
  String get vehicleTitle => 'Truck';

  @override
  String get vehicleAdd => 'Add a truck';

  @override
  String get vehiclePlate => 'Plate number';

  @override
  String get vehiclePlateHint => '01 A 777 BC';

  @override
  String get vehicleMake => 'Make';

  @override
  String get vehicleModel => 'Model';

  @override
  String get vehicleYear => 'Year of manufacture';

  @override
  String get vehicleType => 'Body type';

  @override
  String get vehicleCapacity => 'Capacity (kg)';

  @override
  String get vehicleVolume => 'Volume (m³)';

  @override
  String get vehicleHasTrailer => 'Has a trailer';

  @override
  String get vehicleTrailerType => 'Trailer type';

  @override
  String get vehicleHomeBase => 'Home base';

  @override
  String get vehicleHomeBaseHint =>
      'Return trips to here are offered to you first';

  @override
  String get vehicleCostPerKm => 'Cost per km';

  @override
  String get vehicleSaved => 'Truck saved';

  @override
  String get vTypeTENT => 'Tent';

  @override
  String get vTypeREEFER => 'Reefer';

  @override
  String get vTypeFLATBED => 'Flatbed';

  @override
  String get vTypeTANKER => 'Tanker';

  @override
  String get vTypeCONTAINER => 'Container';

  @override
  String get vTypeDUMP => 'Dump truck';

  @override
  String get vTypeBOX => 'Box';

  @override
  String get vTypeLOWBOY => 'Lowboy';

  @override
  String get vTypeISOTHERMAL => 'Isothermal';

  @override
  String get vTypeVAN => 'Van';

  @override
  String get vTypePLATFORM => 'Platform';

  @override
  String get vTypeOTHER => 'Other';

  @override
  String get loadsTitle => 'Cargo';

  @override
  String get loadPost => 'Post cargo';

  @override
  String get loadTitleLabel => 'Cargo name';

  @override
  String get loadWeight => 'Weight (kg)';

  @override
  String get loadVolume => 'Volume (m³)';

  @override
  String get loadPickupCity => 'Pickup city';

  @override
  String get loadDropoffCity => 'Dropoff city';

  @override
  String get loadPickupAddress => 'Pickup address';

  @override
  String get loadDropoffAddress => 'Dropoff address';

  @override
  String get loadPickupFrom => 'Pickup opens';

  @override
  String get loadPickupUntil => 'Pickup closes';

  @override
  String get loadDeliverBy => 'Deliver by';

  @override
  String get loadBudget => 'Budget';

  @override
  String get loadBudgetMin => 'Minimum';

  @override
  String get loadBudgetMax => 'Maximum';

  @override
  String get loadCargoType => 'Cargo type';

  @override
  String get payCash => 'Cash';

  @override
  String get payTransfer => 'Bank transfer';

  @override
  String get payCard => 'Card';

  @override
  String get payDeferred => 'Deferred payment';

  @override
  String get loadPaymentType => 'Payment type';

  @override
  String get loadBodyType => 'Required body type';

  @override
  String get loadBodyAny => 'Any';

  @override
  String get loadPosted => 'Cargo posted';

  @override
  String get loadEdit => 'Edit cargo';

  @override
  String get loadUpdated => 'Cargo updated';

  @override
  String loadDistance(String km) {
    return '$km km';
  }

  @override
  String get loadApply => 'Place a bid';

  @override
  String get loadApplyPrice => 'Your price';

  @override
  String get loadApplied => 'Bid submitted';

  @override
  String get bidsTitle => 'Received bids';

  @override
  String get bidsEmpty => 'No bids yet';

  @override
  String get bidAccept => 'Accept';

  @override
  String get bidAcceptConfirm =>
      'Accept this bid? A trip is created and the other bids are rejected.';

  @override
  String get bidAccepted => 'Bid accepted';

  @override
  String get bidStatusPENDING => 'Pending';

  @override
  String get bidStatusACCEPTED => 'Accepted';

  @override
  String get bidStatusREJECTED => 'Rejected';

  @override
  String get loadNeedsVerification => 'You must be verified before bidding';

  @override
  String get cargoGENERAL => 'General freight';

  @override
  String get cargoPERISHABLE => 'Perishable';

  @override
  String get cargoFRAGILE => 'Fragile';

  @override
  String get cargoHAZARDOUS => 'Hazardous';

  @override
  String get cargoBULK => 'Bulk';

  @override
  String get cargoLIQUID => 'Liquid';

  @override
  String get cargoOVERSIZED => 'Oversized';

  @override
  String get cargoLIVESTOCK => 'Livestock';

  @override
  String get searchTitle => 'Search';

  @override
  String get searchHint => 'City or cargo name';

  @override
  String get searchTrucksHint => 'City or plate number';

  @override
  String get filterTitle => 'Filters';

  @override
  String get filterFrom => 'From';

  @override
  String get filterTo => 'To';

  @override
  String get filterMinPrice => 'Minimum price';

  @override
  String get filterMaxWeight => 'Maximum weight';

  @override
  String get filterMinCapacity => 'Min. capacity (kg)';

  @override
  String get filterVehicleType => 'Body type';

  @override
  String get filterDate => 'Date';

  @override
  String get sortTitle => 'Sort';

  @override
  String get sortNewest => 'Newest first';

  @override
  String get sortCapacityDesc => 'Capacity: largest first';

  @override
  String get sortBudgetDesc => 'Price: high to low';

  @override
  String get sortBudgetAsc => 'Price: low to high';

  @override
  String get sortPickupSoonest => 'Soonest pickup';

  @override
  String get sortDistance => 'Distance';

  @override
  String filterResults(int count) {
    return '$count results';
  }

  @override
  String get listingsTitle => 'Available trucks';

  @override
  String get listingPublish => 'Advertise a truck';

  @override
  String get listingFrom => 'From';

  @override
  String get listingTo => 'To';

  @override
  String get listingAvailableFrom => 'Available from';

  @override
  String get listingAvailableUntil => 'Available until';

  @override
  String get listingFreeCapacity => 'Free capacity (kg)';

  @override
  String get listingFreeVolume => 'Free volume (m³)';

  @override
  String get listingPricePerKm => 'Price per km';

  @override
  String get listingNote => 'Note';

  @override
  String get listingPublished => 'Listing published';

  @override
  String get listingAnyDestination => 'Any destination';

  @override
  String get listingCancel => 'Withdraw listing';

  @override
  String get tripsTitle => 'Trips';

  @override
  String get tripActive => 'Active';

  @override
  String get tripAll => 'All';

  @override
  String get tripStatusASSIGNED => 'Assigned';

  @override
  String get tripStatusAT_PICKUP => 'At pickup';

  @override
  String get tripStatusLOADED => 'Loaded';

  @override
  String get tripStatusIN_TRANSIT => 'In transit';

  @override
  String get tripStatusAT_DROPOFF => 'At dropoff';

  @override
  String get tripStatusDELIVERED => 'Delivered';

  @override
  String get tripStatusCANCELLED => 'Cancelled';

  @override
  String get loadStatusDRAFT => 'Draft';

  @override
  String get loadStatusOPEN => 'Open';

  @override
  String get loadStatusMATCHED => 'Matched';

  @override
  String get loadStatusIN_TRANSIT => 'In transit';

  @override
  String get loadStatusDELIVERED => 'Delivered';

  @override
  String get loadStatusCANCELLED => 'Cancelled';

  @override
  String get loadStatusEXPIRED => 'Expired';

  @override
  String get listingStatusACTIVE => 'Active';

  @override
  String get listingStatusBOOKED => 'Booked';

  @override
  String get listingStatusEXPIRED => 'Expired';

  @override
  String get listingStatusCANCELLED => 'Cancelled';

  @override
  String get tripUpdateStatus => 'Update status';

  @override
  String get tripPlannedKm => 'Distance';

  @override
  String get tripAgreedPrice => 'Agreed price';

  @override
  String get listingOffer => 'Offer';

  @override
  String get bidMessage => 'Note';

  @override
  String get vehicleTrailer => 'Trailer';

  @override
  String get profileRating => 'Rating';

  @override
  String get notificationsTitle => 'Notifications';

  @override
  String get notificationsEmpty => 'No notifications';

  @override
  String get notificationsMarkAllRead => 'Mark all as read';

  @override
  String get profileTitle => 'Profile';

  @override
  String get profileName => 'Full name';

  @override
  String get profileCompany => 'Company';

  @override
  String get profileTaxId => 'Tax ID';

  @override
  String get profileLanguage => 'Language';

  @override
  String get profileSaved => 'Saved';

  @override
  String get profileSignOutConfirm => 'Sign out of your account?';

  @override
  String get profileMyVehicles => 'My trucks';

  @override
  String get profileVerification => 'Verification status';

  @override
  String get currencyUZS => 'so\'m';

  @override
  String get currencyUSD => '\$';

  @override
  String get currencyLabel => 'Currency';
}

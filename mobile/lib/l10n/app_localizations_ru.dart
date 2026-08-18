// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Russian (`ru`).
class LRu extends L {
  LRu([String locale = 'ru']) : super(locale);

  @override
  String get appName => 'AI-CARGO';

  @override
  String get tagline =>
      'Грузовики Узбекистана проезжают 40% пути пустыми. Мы решаем это с помощью ИИ.';

  @override
  String get actionContinue => 'Продолжить';

  @override
  String get actionCancel => 'Отмена';

  @override
  String get actionSave => 'Сохранить';

  @override
  String get actionRetry => 'Повторить';

  @override
  String get actionSubmit => 'Отправить';

  @override
  String get actionDelete => 'Удалить';

  @override
  String get actionClose => 'Закрыть';

  @override
  String get actionApply => 'Применить';

  @override
  String get actionReset => 'Сбросить';

  @override
  String get actionSignIn => 'Войти';

  @override
  String get actionSignOut => 'Выйти';

  @override
  String get actionSkip => 'Пропустить';

  @override
  String get loading => 'Загрузка…';

  @override
  String get errorGeneric => 'Произошла ошибка';

  @override
  String get errorNetwork =>
      'Нет подключения к интернету. Проверьте соединение.';

  @override
  String get errorTimeout => 'Сервер не ответил. Попробуйте ещё раз.';

  @override
  String get errorServer => 'Ошибка сервера. Попробуйте позже.';

  @override
  String get errorNotFound => 'Не найдено';

  @override
  String get errorNotYours => 'Это вам не принадлежит';

  @override
  String get errorForbidden => 'У вас нет доступа';

  @override
  String get errorSessionExpired => 'Сеанс истёк. Войдите снова.';

  @override
  String get errorAccountInactive => 'Аккаунт заблокирован';

  @override
  String get errorOtpInvalid => 'Неверный код';

  @override
  String get errorOtpExpired => 'Срок кода истёк. Запросите новый.';

  @override
  String get errorOtpAttempts => 'Слишком много попыток. Запросите новый код.';

  @override
  String get errorOtpRateLimited => 'Слишком много запросов. Попробуйте позже.';

  @override
  String get errorLoadNotOpen => 'Этот груз больше не принимает предложения';

  @override
  String get errorBidNotPending => 'Это предложение уже обработано';

  @override
  String get errorTripTransition => 'Статус рейса нельзя так изменить';

  @override
  String get errorDocumentsIncomplete => 'Сначала загрузите все документы';

  @override
  String get errorAlreadySubmitted => 'Уже на рассмотрении';

  @override
  String get errorDocumentLocked => 'Документы нельзя менять во время проверки';

  @override
  String get errorReasonRequired => 'Требуется указать причину';

  @override
  String get errorBudgetRange =>
      'Максимальный бюджет не может быть меньше минимального';

  @override
  String get errorCapacityExceeds =>
      'Свободная вместимость превышает вместимость транспорта';

  @override
  String get errorWindowInPast => 'Дата должна быть в будущем';

  @override
  String get errorFxMissing => 'Курс валюты недоступен. Попробуйте позже.';

  @override
  String get errorStorageUnavailable =>
      'Загрузка временно недоступна. Попробуйте позже.';

  @override
  String get validationRequired => 'Обязательное поле';

  @override
  String get validationPositive => 'Введите число больше нуля';

  @override
  String get validationYear => 'Год должен быть между 1950 и 2100';

  @override
  String get matchTitle => 'AI-подбор транспорта';

  @override
  String get matchFind => 'Подобрать транспорт через AI';

  @override
  String get matchEmpty => 'Подходящий транспорт не найден';

  @override
  String matchStats(int count, int ms) {
    return 'Рассмотрено $count машин за $ms мс';
  }

  @override
  String get matchScore => 'Соответствие';

  @override
  String get matchDeadhead => 'Порожний пробег';

  @override
  String get matchTotalKm => 'Общее расстояние';

  @override
  String get matchSuggested => 'Рекомендуемая цена';

  @override
  String get matchBreakdown => 'Из чего складывается оценка';

  @override
  String get matchBackhaul => 'Обратный рейс';

  @override
  String reasonBackhaulEliminates(String km) {
    return 'Убирает $km км порожнего пробега';
  }

  @override
  String get reasonReturningEmpty => 'Уже возвращается пустым';

  @override
  String reasonNearby(String km) {
    return '$km км от точки загрузки';
  }

  @override
  String get reasonWithinBudget => 'В рамках бюджета';

  @override
  String reasonUnderBudget(String pct) {
    return 'На $pct% дешевле бюджета';
  }

  @override
  String get reasonTopRated => 'Перевозчик с высоким рейтингом';

  @override
  String reasonUtilization(String pct) {
    return 'Загрузка $pct%';
  }

  @override
  String get reasonExperienced => 'Опыт с таким грузом';

  @override
  String reasonArrivesEarly(String h) {
    return 'Прибудет на $h ч раньше';
  }

  @override
  String get reasonMeetsAll => 'Соответствует всем требованиям';

  @override
  String get scoreProximity => 'Близость';

  @override
  String get scoreBackhaul => 'Обратный рейс';

  @override
  String get scorePriceFit => 'Цена';

  @override
  String get scoreReliability => 'Надёжность';

  @override
  String get scoreCapacityFit => 'Загрузка';

  @override
  String get scoreCargoAffinity => 'Опыт с грузом';

  @override
  String get emptyGeneric => 'Пока нет данных';

  @override
  String get onboardingTitle => 'Добро пожаловать';

  @override
  String get onboardingSubtitle => 'Соединяем грузы и транспорт с помощью ИИ';

  @override
  String get introFindWork => 'Находите грузы по вашему маршруту';

  @override
  String get introBackhaul => 'Не возвращайтесь порожняком';

  @override
  String get introVerified => 'Документы всех водителей проверяются';

  @override
  String get chooseLanguage => 'Выберите язык';

  @override
  String get chooseRole => 'Кто вы?';

  @override
  String get roleDriver => 'Водитель';

  @override
  String get roleDriverHint => 'Перевожу грузы';

  @override
  String get roleShipper => 'Грузовладелец';

  @override
  String get roleShipperHint => 'Отправляю грузы';

  @override
  String get roleLogistician => 'Логист';

  @override
  String get roleLogisticianHint => 'Связываю грузы и транспорт';

  @override
  String get roleGuest => 'Войти как гость';

  @override
  String get roleGuestHint => 'Просмотр без регистрации';

  @override
  String get loginTitle => 'Вход';

  @override
  String get loginPhoneLabel => 'Номер телефона';

  @override
  String get loginPhoneHint => '+998 90 123 45 67';

  @override
  String get loginSendCode => 'Отправить код';

  @override
  String get loginCodeTitle => 'Код подтверждения';

  @override
  String loginCodeSentVia(String phone) {
    return 'Код отправлен через Telegram на $phone';
  }

  @override
  String get loginTelegramHint => 'Код придёт в приложение Telegram';

  @override
  String get loginCodeLabel => '6-значный код';

  @override
  String get loginVerify => 'Подтвердить';

  @override
  String loginResendIn(int seconds) {
    return 'Повторная отправка через $seconds с';
  }

  @override
  String get loginResend => 'Отправить код повторно';

  @override
  String get loginNoTelegram =>
      'На этом номере нет Telegram. Используйте номер с Telegram.';

  @override
  String get loginDemoHint => 'Демо-режим: код 000000';

  @override
  String get loginInvalidPhone => 'Введите номер телефона полностью';

  @override
  String get loginInvalidCode => 'Код должен состоять из 6 цифр';

  @override
  String get navHome => 'Главная';

  @override
  String get navSearch => 'Поиск';

  @override
  String get navCargo => 'Грузы';

  @override
  String get navTrucks => 'Транспорт';

  @override
  String get navMyLoads => 'Мои грузы';

  @override
  String get navTrips => 'Рейсы';

  @override
  String get navMap => 'Карта';

  @override
  String get navNotifications => 'Уведомления';

  @override
  String get navAlerts => 'Уведомл.';

  @override
  String get navProfile => 'Профиль';

  @override
  String get guestBannerTitle => 'Вы в гостевом режиме';

  @override
  String get guestBannerBody =>
      'Зарегистрируйтесь, чтобы откликаться и размещать грузы';

  @override
  String get guestSignUp => 'Зарегистрироваться';

  @override
  String get driverHomeTitle => 'Найти работу';

  @override
  String get driverStatsTrips => 'Рейсы';

  @override
  String get driverStatsRating => 'Рейтинг';

  @override
  String get driverStatsEarned => 'Доход';

  @override
  String get driverNoVehicle => 'Сначала зарегистрируйте транспорт';

  @override
  String get driverAddVehicle => 'Добавить транспорт';

  @override
  String get shipperHomeTitle => 'Мои грузы';

  @override
  String get shipperPostLoad => 'Разместить груз';

  @override
  String get shipperStatsOpen => 'Открытые';

  @override
  String get shipperStatsInTransit => 'В пути';

  @override
  String get shipperStatsDelivered => 'Доставлено';

  @override
  String get logisticianHomeTitle => 'Рынок';

  @override
  String get logisticianOpenLoads => 'Открытые грузы';

  @override
  String get logisticianAvailableTrucks => 'Свободный транспорт';

  @override
  String get logisticianEmptyKmSaved => 'Сэкономлено порожних км';

  @override
  String get verificationTitle => 'Проверка';

  @override
  String get verificationStatusDraft => 'Не отправлено';

  @override
  String get verificationStatusPending => 'На проверке';

  @override
  String get verificationStatusApproved => 'Подтверждено';

  @override
  String get verificationStatusRejected => 'Отклонено';

  @override
  String get verificationStatusSuspended => 'Приостановлено';

  @override
  String get verificationPendingBody =>
      'Документы на проверке. Обычно занимает 1 рабочий день.';

  @override
  String get verificationApprovedBody =>
      'Вы подтверждены. Теперь можно откликаться на заказы.';

  @override
  String verificationRejectedBody(String reason) {
    return 'Причина отказа: $reason';
  }

  @override
  String get verificationSubmit => 'Отправить на проверку';

  @override
  String verificationDocumentsProgress(int uploaded, int total) {
    return 'Загружено $uploaded из $total документов';
  }

  @override
  String get verificationMissing => 'Не загруженные документы';

  @override
  String get docVehiclePhoto => 'Фото транспорта';

  @override
  String get docTechPassportFront => 'Тех паспорт (лицевая)';

  @override
  String get docTechPassportBack => 'Тех паспорт (оборот)';

  @override
  String get docDriverLicense => 'Водительское удостоверение';

  @override
  String get docOther => 'Другой документ';

  @override
  String get docUpload => 'Загрузить';

  @override
  String get docReplace => 'Заменить';

  @override
  String get docTakePhoto => 'Сфотографировать';

  @override
  String get docFromGallery => 'Выбрать из галереи';

  @override
  String get docUploading => 'Загрузка…';

  @override
  String get docTooLarge => 'Файл слишком большой';

  @override
  String get vehicleTitle => 'Транспорт';

  @override
  String get vehicleAdd => 'Добавить транспорт';

  @override
  String get vehiclePlate => 'Гос. номер';

  @override
  String get vehiclePlateHint => '01 A 777 BC';

  @override
  String get vehicleMake => 'Марка';

  @override
  String get vehicleModel => 'Модель';

  @override
  String get vehicleYear => 'Год выпуска';

  @override
  String get vehicleType => 'Тип кузова';

  @override
  String get vehicleCapacity => 'Грузоподъёмность (кг)';

  @override
  String get vehicleVolume => 'Объём (м³)';

  @override
  String get vehicleHasTrailer => 'Есть прицеп';

  @override
  String get vehicleTrailerType => 'Тип прицепа';

  @override
  String get vehicleHomeBase => 'Базовое местоположение';

  @override
  String get vehicleHomeBaseHint =>
      'Обратные рейсы сюда будут предлагаться вам в первую очередь';

  @override
  String get vehicleCostPerKm => 'Цена за 1 км';

  @override
  String get vehicleSaved => 'Транспорт сохранён';

  @override
  String get vTypeTENT => 'Тент';

  @override
  String get vTypeREEFER => 'Рефрижератор';

  @override
  String get vTypeFLATBED => 'Открытая платформа';

  @override
  String get vTypeTANKER => 'Цистерна';

  @override
  String get vTypeCONTAINER => 'Контейнер';

  @override
  String get vTypeDUMP => 'Самосвал';

  @override
  String get vTypeBOX => 'Закрытый кузов';

  @override
  String get vTypeLOWBOY => 'Трал';

  @override
  String get vTypeISOTHERMAL => 'Изотерма';

  @override
  String get vTypeVAN => 'Фургон';

  @override
  String get vTypePLATFORM => 'Платформа';

  @override
  String get vTypeOTHER => 'Другое';

  @override
  String get loadsTitle => 'Грузы';

  @override
  String get loadPost => 'Разместить груз';

  @override
  String get loadTitleLabel => 'Название груза';

  @override
  String get loadWeight => 'Вес (кг)';

  @override
  String get loadVolume => 'Объём (м³)';

  @override
  String get loadPickupCity => 'Город погрузки';

  @override
  String get loadDropoffCity => 'Город разгрузки';

  @override
  String get loadPickupAddress => 'Адрес погрузки';

  @override
  String get loadDropoffAddress => 'Адрес разгрузки';

  @override
  String get loadPickupFrom => 'Начало погрузки';

  @override
  String get loadPickupUntil => 'Конец погрузки';

  @override
  String get loadDeliverBy => 'Срок доставки';

  @override
  String get loadBudget => 'Бюджет';

  @override
  String get loadBudgetMin => 'Минимум';

  @override
  String get loadBudgetMax => 'Максимум';

  @override
  String get loadCargoType => 'Тип груза';

  @override
  String get payCash => 'Наличные';

  @override
  String get payTransfer => 'Перечисление';

  @override
  String get payCard => 'Пластиковая карта';

  @override
  String get payDeferred => 'Отсрочка платежа';

  @override
  String get loadPaymentType => 'Тип оплаты';

  @override
  String get loadBodyType => 'Требуемый тип кузова';

  @override
  String get loadBodyAny => 'Не важно';

  @override
  String get loadPosted => 'Груз размещён';

  @override
  String get loadEdit => 'Редактировать груз';

  @override
  String get loadUpdated => 'Груз обновлён';

  @override
  String loadDistance(String km) {
    return '$km км';
  }

  @override
  String get loadApply => 'Откликнуться';

  @override
  String get loadApplyPrice => 'Ваша цена';

  @override
  String get loadApplied => 'Отклик отправлен';

  @override
  String get bidsTitle => 'Полученные предложения';

  @override
  String get bidsEmpty => 'Предложений пока нет';

  @override
  String get bidAccept => 'Принять';

  @override
  String get bidAcceptConfirm =>
      'Принять это предложение? Будет создан рейс, остальные предложения отклонятся.';

  @override
  String get bidAccepted => 'Предложение принято';

  @override
  String get bidStatusPENDING => 'Ожидает';

  @override
  String get bidStatusACCEPTED => 'Принято';

  @override
  String get bidStatusREJECTED => 'Отклонено';

  @override
  String get loadNeedsVerification =>
      'Чтобы откликаться, нужно пройти проверку';

  @override
  String get cargoGENERAL => 'Обычный груз';

  @override
  String get cargoPERISHABLE => 'Скоропортящийся';

  @override
  String get cargoFRAGILE => 'Хрупкий';

  @override
  String get cargoHAZARDOUS => 'Опасный';

  @override
  String get cargoBULK => 'Насыпной';

  @override
  String get cargoLIQUID => 'Жидкий';

  @override
  String get cargoOVERSIZED => 'Негабаритный';

  @override
  String get cargoLIVESTOCK => 'Живой скот';

  @override
  String get searchTitle => 'Поиск';

  @override
  String get searchHint => 'Город или название груза';

  @override
  String get searchTrucksHint => 'Город или гос. номер';

  @override
  String get filterTitle => 'Фильтры';

  @override
  String get filterFrom => 'Откуда';

  @override
  String get filterTo => 'Куда';

  @override
  String get filterMinPrice => 'Минимальная цена';

  @override
  String get filterMaxWeight => 'Максимальный вес';

  @override
  String get filterMinCapacity => 'Мин. грузоподъёмность (кг)';

  @override
  String get filterVehicleType => 'Тип кузова';

  @override
  String get filterDate => 'Дата';

  @override
  String get sortTitle => 'Сортировка';

  @override
  String get sortNewest => 'Сначала новые';

  @override
  String get sortCapacityDesc => 'Вместимость: по убыванию';

  @override
  String get sortBudgetDesc => 'Цена: по убыванию';

  @override
  String get sortBudgetAsc => 'Цена: по возрастанию';

  @override
  String get sortPickupSoonest => 'Ближайшая дата';

  @override
  String get sortDistance => 'Расстояние';

  @override
  String filterResults(int count) {
    return '$count результатов';
  }

  @override
  String get listingsTitle => 'Свободный транспорт';

  @override
  String get listingPublish => 'Разместить транспорт';

  @override
  String get listingFrom => 'Откуда';

  @override
  String get listingTo => 'Куда';

  @override
  String get listingAvailableFrom => 'Свободен с';

  @override
  String get listingAvailableUntil => 'Свободен до';

  @override
  String get listingFreeCapacity => 'Свободная грузоподъёмность (кг)';

  @override
  String get listingFreeVolume => 'Свободный объём (м³)';

  @override
  String get listingPricePerKm => 'Цена за 1 км';

  @override
  String get listingNote => 'Примечание';

  @override
  String get listingPublished => 'Объявление размещено';

  @override
  String get listingAnyDestination => 'Направление не важно';

  @override
  String get listingCancel => 'Снять объявление';

  @override
  String get tripsTitle => 'Рейсы';

  @override
  String get tripActive => 'Активные';

  @override
  String get tripAll => 'Все';

  @override
  String get tripStatusASSIGNED => 'Назначен';

  @override
  String get tripStatusAT_PICKUP => 'На погрузке';

  @override
  String get tripStatusLOADED => 'Загружен';

  @override
  String get tripStatusIN_TRANSIT => 'В пути';

  @override
  String get tripStatusAT_DROPOFF => 'На разгрузке';

  @override
  String get tripStatusDELIVERED => 'Доставлен';

  @override
  String get tripStatusCANCELLED => 'Отменён';

  @override
  String get loadStatusDRAFT => 'Черновик';

  @override
  String get loadStatusOPEN => 'Открыт';

  @override
  String get loadStatusMATCHED => 'Подобран';

  @override
  String get loadStatusIN_TRANSIT => 'В пути';

  @override
  String get loadStatusDELIVERED => 'Доставлен';

  @override
  String get loadStatusCANCELLED => 'Отменён';

  @override
  String get loadStatusEXPIRED => 'Истёк';

  @override
  String get listingStatusACTIVE => 'Активно';

  @override
  String get listingStatusBOOKED => 'Забронировано';

  @override
  String get listingStatusEXPIRED => 'Истекло';

  @override
  String get listingStatusCANCELLED => 'Отменено';

  @override
  String get tripUpdateStatus => 'Обновить статус';

  @override
  String get tripPlannedKm => 'Расстояние';

  @override
  String get tripAgreedPrice => 'Согласованная цена';

  @override
  String get listingOffer => 'Предложение';

  @override
  String get bidMessage => 'Комментарий';

  @override
  String get vehicleTrailer => 'Прицеп';

  @override
  String get profileRating => 'Рейтинг';

  @override
  String get notificationsTitle => 'Уведомления';

  @override
  String get notificationsEmpty => 'Уведомлений нет';

  @override
  String get notificationsMarkAllRead => 'Отметить все прочитанными';

  @override
  String get profileTitle => 'Профиль';

  @override
  String get profileName => 'Имя и фамилия';

  @override
  String get profileCompany => 'Компания';

  @override
  String get profileTaxId => 'ИНН';

  @override
  String get profileLanguage => 'Язык';

  @override
  String get profileSaved => 'Сохранено';

  @override
  String get profileSignOutConfirm => 'Выйти из аккаунта?';

  @override
  String get profileMyVehicles => 'Мой транспорт';

  @override
  String get profileVerification => 'Статус проверки';

  @override
  String get currencyUZS => 'сум';

  @override
  String get currencyUSD => '\$';

  @override
  String get currencyLabel => 'Валюта';
}

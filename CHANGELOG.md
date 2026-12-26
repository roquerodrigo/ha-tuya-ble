# Changelog

## [2.0.0](https://github.com/roquerodrigo/ha-tuya-ble/compare/v1.2.2...v2.0.0) (2026-12-26)

This release requires Home Assistant 2026.12.3, fixes several connection and setup problems, and improves diagnostics and logging.

### Breaking changes

- Home Assistant 2026.12.3 or newer is now required, so update it first; sensors and settings need no changes. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))

### New features

- Enabling debug logging for the integration now also includes the messages of the Tuya BLE library. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))
- The integration now declares its category and Bluetooth connectivity, so it can be found by them in the Home Assistant Marketplace. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))

### Improvements

- The setup and options forms now explain each of their fields. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))
- Diagnostics now include every value the sensor sent, with its type, and no longer contain Bluetooth addresses. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))
- A sensor outage is now logged once as information when it starts and once when it ends, without the Bluetooth address. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))
- Entities now have the `icon` attribute. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))

### Bug fixes

- Home Assistant recording a discovery no longer reloads the integration and causes an extra connection to the sensor. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))
- Reloading or unloading during a reading no longer leaves the reading running or opens a second connection to the sensor. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))
- Unexpected errors now increase the wait before the next reading attempt, as other failures already did. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))
- A sensor that does not answer the handshake now triggers reauthentication only after three times in a row. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))
- Reconfiguring an entry that failed to start now reloads it and keeps the chosen product. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))
- Adding a sensor no longer fails when it goes out of range while the form is open. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))
- A value the sensor did not report is now shown as unknown, never as zero. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))
- Tuya account lookups no longer reuse cookies from earlier lookups, including those made with a different account. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))
- Diagnostics can now be downloaded when the integration failed to load. ([#58](https://github.com/roquerodrigo/ha-tuya-ble/pull/58))

## [1.2.2](https://github.com/roquerodrigo/ha-tuya-ble/compare/v1.2.1...v1.2.2) (2026-11-30)

### Improvements

- Updated the bundled tuya-ble-sdk library to version 0.1.4, which refreshes its own dependencies; nothing the integration exposes changes. ([#51](https://github.com/roquerodrigo/ha-tuya-ble/pull/51))

## [1.2.1](https://github.com/roquerodrigo/ha-tuya-ble/compare/v1.2.0...v1.2.1) (2026-08-30)


### Bug Fixes

* stop asking a failing device for a reading at full rate ([b75c6be](https://github.com/roquerodrigo/ha-tuya-ble/commit/b75c6bec17598cbe35994b4a31acbd82a86d1669))


### Dependencies

* bump tuya-ble-sdk to 0.1.3 ([e699ec2](https://github.com/roquerodrigo/ha-tuya-ble/commit/e699ec27a7f422463ba104f58a63c6de49f0faad))


### Documentation

* point the architecture map at the sensor package ([9380cf8](https://github.com/roquerodrigo/ha-tuya-ble/commit/9380cf8e102888d9b6091c85ebf054933dccf9ee))

## [1.2.0](https://github.com/roquerodrigo/ha-tuya-ble/compare/v1.1.0...v1.2.0) (2026-08-24)


### Features

* **hacs:** ship the install zip with every release ([7ebdf2a](https://github.com/roquerodrigo/ha-tuya-ble/commit/7ebdf2a011a774f07791e6f4606a06bbbe1a7743))


### Development Dependencies

* **deps-dev:** bump the python-deps group with 4 updates ([1a79c58](https://github.com/roquerodrigo/ha-tuya-ble/commit/1a79c5815074728eb57a17d9f778eacd2591e2e5))

## [1.1.0](https://github.com/roquerodrigo/ha-tuya-ble/compare/v1.0.0...v1.1.0) (2026-08-23)


### Features

* read the credentials from the Tuya account ([f746791](https://github.com/roquerodrigo/ha-tuya-ble/commit/f7467911d006ad61a1e5df4d74cd5134839db535))


### Dependencies

* pin the SDK release that carries the account client ([b06ea09](https://github.com/roquerodrigo/ha-tuya-ble/commit/b06ea09ccd854705c0d97359348f4775c7b7ff3d))

## 1.0.0 (2026-08-19)


### Features

* read a Tuya BLE soil sensor over Bluetooth ([419ad9f](https://github.com/roquerodrigo/ha-tuya-ble/commit/419ad9f54a4aa9161bb64a93f4cdb47e2fa70da7))
* scaffold the Tuya BLE integration ([df8a1f3](https://github.com/roquerodrigo/ha-tuya-ble/commit/df8a1f3b9b43dd8269b557f3d451332e60eef3e7))
* ship Tuya's brand assets ([d865714](https://github.com/roquerodrigo/ha-tuya-ble/commit/d865714d1aa205f65e176cc3ca4881ca120790dd))


### Bug Fixes

* apply the conventions review ([e5b8a25](https://github.com/roquerodrigo/ha-tuya-ble/commit/e5b8a259899d47bcf4c8f99bca27635066236480))
* ask which product a bound device is ([08a253b](https://github.com/roquerodrigo/ha-tuya-ble/commit/08a253bb666e964886f9b850d88f710fc0c13cff))
* merge a partial report over the previous values ([cdbe0a2](https://github.com/roquerodrigo/ha-tuya-ble/commit/cdbe0a2c5f6df8c91ff34092eea9c833aa6a167f))
* name the device in the user's language ([7881fae](https://github.com/roquerodrigo/ha-tuya-ble/commit/7881faee050aafd884816c1ee705f6ac69acdb35))
* read the device on a timer, not only on advertisements ([ec1274c](https://github.com/roquerodrigo/ha-tuya-ble/commit/ec1274ced88febf733f2134be7c00b1e062c0137))


### Dependencies

* bump tuya-ble-sdk to 0.1.1 ([759a580](https://github.com/roquerodrigo/ha-tuya-ble/commit/759a5800bdb508202c281aba44dbaea2a8d1907f))
* pin the SDK to the version the release will carry ([3a1fda2](https://github.com/roquerodrigo/ha-tuya-ble/commit/3a1fda2e370372b6586aeaaaf7eb9e75c6333e4d))


### Documentation

* drop the brands-repository claim ([bbc9f5d](https://github.com/roquerodrigo/ha-tuya-ble/commit/bbc9f5d94e2be0127badf3854b77f30fc188f3e6))
* record the outstanding brand artwork ([8c600ec](https://github.com/roquerodrigo/ha-tuya-ble/commit/8c600ec387250b5c4178fcfa9011edd8adf4c521))
* record what a bound device broadcasts ([176ae6f](https://github.com/roquerodrigo/ha-tuya-ble/commit/176ae6fe1a0924e4b21f7f362f2a7a0d43870e2d))

## Changelog

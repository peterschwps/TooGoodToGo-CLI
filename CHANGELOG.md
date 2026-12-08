# Changelog

## [0.1.10](https://github.com/peterschwps/TooGoodToGo-CLI/compare/v0.1.9...v0.1.10) (2026-12-08)


### Documentation

* remove emoji from documentation link ([765166e](https://github.com/peterschwps/TooGoodToGo-CLI/commit/765166e7ee84cd8d920fe3309631ec26f2ebbe3a))
* remove tip regarding Bunq credit cards ([e261957](https://github.com/peterschwps/TooGoodToGo-CLI/commit/e261957b2c480a5747ece4f8a686a77532ce056f))

## [0.1.9](https://github.com/peterschwps/TooGoodToGo-CLI/compare/v0.1.8...v0.1.9) (2026-12-07)


### Features

* abort uncompleted orders ([#99](https://github.com/peterschwps/TooGoodToGo-CLI/issues/99)) ([ce5d71b](https://github.com/peterschwps/TooGoodToGo-CLI/commit/ce5d71bb3812b3f6def0dedfb4b1b7cc19b9f7ef))


### Bug Fixes

* only ask to sleep until the next sales window on items that are out of stock ([#94](https://github.com/peterschwps/TooGoodToGo-CLI/issues/94)) ([147fbba](https://github.com/peterschwps/TooGoodToGo-CLI/commit/147fbbad84b23bcda7884edd6dc17bc5fc7310a9))


### Documentation

* add FAQ for USER_BLOCKED state ([#98](https://github.com/peterschwps/TooGoodToGo-CLI/issues/98)) ([ad6d20f](https://github.com/peterschwps/TooGoodToGo-CLI/commit/ad6d20ffb02ca50dc6973bd970321f68573c7e31))

## [0.1.8](https://github.com/peterschwps/TooGoodToGo-CLI/compare/v0.1.7...v0.1.8) (2026-10-22)


### Bug Fixes

* catch errors when creating an order ([#86](https://github.com/peterschwps/TooGoodToGo-CLI/issues/86)) ([47a66a9](https://github.com/peterschwps/TooGoodToGo-CLI/commit/47a66a934a6186e8b6f7088a63ceec6d8afa921e))

## [0.1.7](https://github.com/peterschwps/TooGoodToGo-CLI/compare/v0.1.6...v0.1.7) (2026-10-21)


### Performance

* monitoring performance ([#79](https://github.com/peterschwps/TooGoodToGo-CLI/issues/79)) ([144309f](https://github.com/peterschwps/TooGoodToGo-CLI/commit/144309f6d0844080f061c4c6956924b56dc538af))

## [0.1.6](https://github.com/peterschwps/TooGoodToGo-CLI/compare/v0.1.5...v0.1.6) (2026-10-03)


### Features

* add cooldown handling for the internal Datadome solver ([28e3c2e](https://github.com/peterschwps/TooGoodToGo-CLI/commit/28e3c2e670ee66e6e06ad8a407df00a5a6f13a6a))

## [0.1.5](https://github.com/peterschwps/TooGoodToGo-CLI/compare/v0.1.4...v0.1.5) (2026-08-25)


### Features

* add internal solver for Datadome challenges ([#63](https://github.com/peterschwps/TooGoodToGo-CLI/issues/63)) ([1c9ec8f](https://github.com/peterschwps/TooGoodToGo-CLI/commit/1c9ec8fd62aebb89e8d4075a7ddaa48f7a6919c5))

## [0.1.4](https://github.com/peterschwps/TooGoodToGo-CLI/compare/v0.1.3...v0.1.4) (2026-08-13)


### Features

* update endpoints ([#61](https://github.com/peterschwps/TooGoodToGo-CLI/issues/61)) ([b690b67](https://github.com/peterschwps/TooGoodToGo-CLI/commit/b690b679c0e26f49223ad2652f75b855a6e261af))

## [0.1.3](https://github.com/peterschwps/TooGoodToGo-CLI/compare/v0.1.2...v0.1.3) (2026-08-08)

### Migration
Existing `settings.ini` files keep working. To use the new monitoring
window, add the `START_TIME` / `END_TIME` keys under `[MONITOR]`
(or set both to `HH:MM:SS`). See the [configuration docs](https://peterschwps.com/docs/tgtg/configuration/).


### Features

* add monitor times ([#57](https://github.com/peterschwps/TooGoodToGo-CLI/issues/57)) ([34840c4](https://github.com/peterschwps/TooGoodToGo-CLI/commit/34840c4b9183a400a7e9588ee03d0ce3f9213815))


### Bug Fixes

* **docs:** use full-bleed favicon without rounded corners ([12d61a2](https://github.com/peterschwps/TooGoodToGo-CLI/commit/12d61a21ea40e0d1d3fe61054b8ee75fbfe03307))
* fixed nested callout ([b46b808](https://github.com/peterschwps/TooGoodToGo-CLI/commit/b46b808397d57d44a8310b2efd7046c1e1a9abfe))

## [0.1.2](https://github.com/peterschwps/TooGoodToGo-CLI/compare/v0.1.1...v0.1.2) (2026-07-19)


### Features

* add social preview cards (OG/Twitter) ([#46](https://github.com/peterschwps/TooGoodToGo-CLI/issues/46)) ([e6d8e62](https://github.com/peterschwps/TooGoodToGo-CLI/commit/e6d8e62adb2ae79330550d3bb02e77e181fff40a))
* **docs:** shadcn-style theme restyle with Geist ([#50](https://github.com/peterschwps/TooGoodToGo-CLI/issues/50)) ([a419ec6](https://github.com/peterschwps/TooGoodToGo-CLI/commit/a419ec62e6d2da16828c62e92fee283322864656))
* seo content ([#47](https://github.com/peterschwps/TooGoodToGo-CLI/issues/47)) ([c9ef22b](https://github.com/peterschwps/TooGoodToGo-CLI/commit/c9ef22b81701b6ec261b0a52e7b1800f01093dc0))


### Bug Fixes

* **docs:** keep the desktop sidebar title unstyled ([#51](https://github.com/peterschwps/TooGoodToGo-CLI/issues/51)) ([48eb7ab](https://github.com/peterschwps/TooGoodToGo-CLI/commit/48eb7ab69bea450e48c345063bd51b1075d25bc2))


### Documentation

* add MkDocs Material documentation site ([#39](https://github.com/peterschwps/TooGoodToGo-CLI/issues/39)) ([5e0fc0f](https://github.com/peterschwps/TooGoodToGo-CLI/commit/5e0fc0fac136e08f9fc17a5e9c7660216c8a2092))
* hide table of contents on the home page ([#44](https://github.com/peterschwps/TooGoodToGo-CLI/issues/44)) ([a82cf98](https://github.com/peterschwps/TooGoodToGo-CLI/commit/a82cf983acfd0fd35758067bacd2356bb0c6ab84))
* readable table-of-contents labels for config sections ([#42](https://github.com/peterschwps/TooGoodToGo-CLI/issues/42)) ([b7619e5](https://github.com/peterschwps/TooGoodToGo-CLI/commit/b7619e5e814a8df98eb267e56a8750c6f2bc8f78))
* refine the llms.txt description ([#49](https://github.com/peterschwps/TooGoodToGo-CLI/issues/49)) ([b8baf4f](https://github.com/peterschwps/TooGoodToGo-CLI/commit/b8baf4f62671f9f013cda3de10f81864fa3abcf5))
* remove dead subpath robots.txt ([#45](https://github.com/peterschwps/TooGoodToGo-CLI/issues/45)) ([0ad68e5](https://github.com/peterschwps/TooGoodToGo-CLI/commit/0ad68e58c4b5ab12eaea574d651b1b215cf37d85))

## [0.1.1](https://github.com/peterschwps/TooGoodToGo-CLI/compare/v0.1.0...v0.1.1) (2026-05-25)


### Features

* add option to register a new account ([#35](https://github.com/peterschwps/TooGoodToGo-CLI/issues/35)) ([d90d3f0](https://github.com/peterschwps/TooGoodToGo-CLI/commit/d90d3f059a3f522496a71b6bdf8b829081d6b1a8))


### Documentation

* clean up templates post-release ([#31](https://github.com/peterschwps/TooGoodToGo-CLI/issues/31)) ([56c1026](https://github.com/peterschwps/TooGoodToGo-CLI/commit/56c10269f07c0e26b78baf2e6489e514ce5993bc))
* replaced with shorter gif ([#32](https://github.com/peterschwps/TooGoodToGo-CLI/issues/32)) ([8083414](https://github.com/peterschwps/TooGoodToGo-CLI/commit/808341401a7879888cc190e4911b967496df4789))
* updated one-liner description ([#28](https://github.com/peterschwps/TooGoodToGo-CLI/issues/28)) ([f39835c](https://github.com/peterschwps/TooGoodToGo-CLI/commit/f39835c70b04261e863b0d1ec132e8b8d3241c5a))

## Changelog

All notable changes to this project will be documented in this file.

This project adheres to [Semantic Versioning](https://semver.org/) and uses
[Conventional Commits](https://www.conventionalcommits.org/). The changelog is
maintained automatically by [release-please](https://github.com/googleapis/release-please).

import base64
import json
import re
from collections.abc import Callable
from time import sleep, time
from typing import Any
from uuid import uuid4

import requests
from bs4 import BeautifulSoup

from tgtg_cli.apis.base import BaseClient
from tgtg_cli.cli.config import Config
from tgtg_cli.cli.types import (
    AbortOrderResult,
    AuthByEmailLoginResult,
    AuthByEmailRegistrationResult,
    AuthByRequestPinResult,
    CancelOrderResult,
    CreateOrderResult,
    DatadomeCaptchaResult,
    DiscoverBucketResult,
    DiscoverResult,
    Error,
    FavoritesResult,
    ItemResult,
    OnStartupResult,
    OrdersActiveResult,
    OrderStatusResult,
    PaymentAdditionalAuthorizationResult,
    PaymentResult,
    PayOrderResult,
    RefreshTokenResult,
    SignUpByEmailResult,
    StoreResult,
)
from tgtg_cli.utils.captcha import solve_datadome
from tgtg_cli.utils.exceptions import (
    AuthorizationError,
    InvalidSession,
    TooManyRequests,
    UnexpectedResponse,
)
from tgtg_cli.utils.models import SessionTokens

TGTG_URL = "https://api.toogoodtogo.com/api/"
DATADOME_SOLVER_URL = "https://peterschwps.com/api/tgtg/datadome"

THREE_DS2_SDK_VERSION = "2.2.26"


class Endpoints:
    AUTH_BY_EMAIL = TGTG_URL + "auth/v5/authByEmail"
    AUTH_BY_REQUEST_PIN = TGTG_URL + "auth/v5/authByRequestPin"
    AUTH_BY_REQUEST_POLLING_ID = TGTG_URL + "auth/v5/authByRequestPollingId"
    SIGN_UP_BY_EMAIL = TGTG_URL + "auth/v5/signUpByEmail"
    DISCOVER = TGTG_URL + "discover/v2/"
    DISCOVER_BUCKET = TGTG_URL + "discover/v1/bucket"
    FAVORITES = TGTG_URL + "item/v9/favorites"
    ITEM = TGTG_URL + "item/v9/{item_id}"
    ON_STARTUP = TGTG_URL + "app/v1/onStartup"
    ORDER_ABORT = TGTG_URL + "order/v8/{order_id}/abort"
    ORDER_CANCEL = TGTG_URL + "order/v8/{order_id}/cancel"
    ORDER_CREATE = TGTG_URL + "order/v8/create/{item_id}"
    ORDER_PAY = TGTG_URL + "order/v8/{order_id}/pay"
    ORDER_STATUS = TGTG_URL + "order/v8/{order_id}"
    ORDERS_ACTIVE = TGTG_URL + "order/v8/active"
    PAYMENT = TGTG_URL + "payment/v4/{payment_id}"
    PAYMENT_ADDITIONAL_AUTHORIZATION = (
        TGTG_URL + "payment/v4/{payment_id}/additionalAuthorization"
    )
    REFRESH_TOKEN = TGTG_URL + "token/v1/refresh"
    STORE = TGTG_URL + "store/v4/{store_id}"


class TGTG(BaseClient):
    def __init__(self, config: Config):
        self._config = config

        # Callback for console output handling during the solver cooldown
        self.on_solver_cooldown: Callable[[int], None] | None = None

        # Configure session
        self.user_agent = (
            f"TGTG/{self._get_latest_app_version()} Dalvik/2.1.0 "
            f"(Linux; U; Android {self._config.device.android_version}; "
            f"{self._config.device.model} "
            f"Build/{self._config.device.build_number})"
        )
        super().__init__(
            config=self._config,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "X-Correlation-ID": str(uuid4()),
                "User-Agent": self.user_agent,
                "Accept": "application/json",
                "Accept-Language": "en-GB",
                "Accept-Encoding": "gzip, deflate",
            },
            proxy=self._config.settings.account.proxy,
        )

        # Add datadome cookie if previously saved to file
        self.session.cookies.update(config.load_datadome_cookie())

        # Add Authorization header if cached session tokens are available
        self.tokens = self._config.get_session_tokens()

    @property
    def tokens(self) -> SessionTokens | None:
        return self._tokens

    @tokens.setter
    def tokens(self, tokens: SessionTokens | None) -> None:
        """
        Updates the session tokens and the Authorization header of the current
        session.

        Args:
            tokens (SessionTokens | None): Session tokens to set. If None, the
                                           Authorization header will be removed
                                           which essentially logs out the user.
        """
        self._tokens = tokens
        if tokens:
            self._set_bearer_token(access_token=tokens.access_token)
        else:
            self.session.headers.pop("Authorization", None)

    def _get_latest_app_version(self) -> str:
        """
        Fetches the latest app version from the Google Play Store. If an error
        occurs APK Mirror is used as a backup source.

        Raises:
            UnexpectedResponse: If the latest app version could not be found.

        Returns:
            str: Latest app version.
        """
        # Search pattern for: XX.X/XX.X/XX, e.g. 26.4.1, 26.2.10 or 25.12.3
        search_pattern = r"\b\d{2}\.\d{1,2}\.\d{1,2}\b"

        # Google Play Store
        response = requests.get(
            url="https://play.google.com/store/apps/details",
            params={
                "id": "com.app.tgtg",
                "hl": "de",
            },
            timeout=10,
        )
        soup = BeautifulSoup(response.text, "html.parser")
        script_section = soup.find(attrs={"class": "ds:5"})
        match = re.search(
            search_pattern,
            script_section.get_text() if script_section else "",
        )
        if match:
            return match.group(0)

        # Backup: APK Mirror
        response = requests.get(
            url=(
                "https://www.apkmirror.com/apk/too-good-to-go-aps/"
                "too-good-to-go-fight-food-waste-save-great-food/"
            ),
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        soup = BeautifulSoup(response.text, "html.parser")
        last_version_section = soup.find("a", class_="fontBlack")
        match = re.search(
            search_pattern,
            last_version_section.get_text() if last_version_section else "",
        )
        if match:
            return match.group(0)
        else:
            raise UnexpectedResponse("Failed to get the latest APK version.")

    def _handle_internal_errors(
        self,
        request: requests.PreparedRequest,
        response: requests.Response,
    ) -> tuple[bool, requests.Response | None]:
        """
        Implementation of the _handle_internal_errors method of the BaseClient
        for TGTG-specific errors.

        This includes handling of invalid JWT tokens and Datadome captchas. If
        the usage of CapSolver is enabled in the settings and a captcha is
        triggered on login, the captcha is solved and the request is retried.
        However, CapSolver won't be used for any other requests to prevent
        unnecessary solves, e.g. when monitoring with a low delay that triggers
        a captcha.

        Args:
            request (requests.PreparedRequest): Request that triggered an
                                                error.
            response (requests.Response): Response of the request that
                                          triggered an error.

        Raises:
            InvalidSession: If the session tokens are invalid and cannot be
                            refreshed.
            AuthorizationError: If captcha solving with CapSolvers succeeds
                                but access remains blocked.
            TooManyRequests: If all retry attempts result 429 status codes.
                             This means that the IP has been blocked
                             temporarily for sending too many requests.

        Returns:
            tuple[bool, requests.Response | None]: Tuple indicating whether an
                                                   UnexpectedResponse should be
                                                   raised to exit the program
                                                   and the last response of all
                                                   retry attempts.
        """
        # API errors
        if response.status_code == 401:
            # Additional check to prevent infinite loops
            # For invalid JWT tokens, the refresh method is called, which could
            # result in more 401 errors, thus creating an infinite loop
            if self.quit_on_failed_retry:
                if (
                    response.url == Endpoints.REFRESH_TOKEN
                    and "UNAUTHORIZED" in response.text
                ):
                    raise InvalidSession("Unable to refresh session.")
                return True, None
            else:
                try:
                    error = response.json()

                    # Expired / Invalid JWT Token
                    # Example response: {"errors":[{"code":"UNAUTHORIZED",
                    # "message":"Could not authenticate JwtToken(
                    # principal=null, type=ACCESS,
                    # requestAudit=Optional[RequestAudit[clientIp=<redacted>,
                    # clientUserAgent=<redacted>]]) because: Invalid token
                    # for: AuthTokenRequest(tokenType=ACCESS,
                    # clientIp=<redacted>, clientUserAgent=<redacted>"}]}
                    if error["errors"][0]["code"] == "UNAUTHORIZED" and error[
                        "errors"
                    ][0]["message"].startswith(
                        "Could not authenticate JwtToken"
                    ):
                        self.quit_on_failed_retry = True

                        # Refresh and update tokens of current session
                        if self.tokens:
                            tokens = self.refresh_tokens(
                                refresh_token=self.tokens.refresh_token
                            )
                            self.tokens = SessionTokens.from_api(tokens)

                            # Save new tokens to cache
                            if self.tokens:
                                self._config.save_session(tokens=self.tokens)

                        # Resend failed request
                        self._update_prepared_request(request)
                        response = self.session.send(request)
                        if response.status_code in (
                            requests.codes.OK,
                            requests.codes.CREATED,
                            requests.codes.ACCEPTED,
                            requests.codes.NO_CONTENT,
                        ):
                            return False, response
                        else:
                            return True, response

                    # Handle invalid tokens
                    # (e.g. tampered tokens or wrong format)
                    elif (
                        error["errors"][0]["code"] == "UNAUTHORIZED"
                        and error["errors"][0]["message"] == "Invalid token"
                    ):
                        raise InvalidSession("Session tokens are invalid.")

                    # Other unexpected errors
                    else:
                        return True, None

                # All errors that occur during retry attempts of methods called
                # from within this function, that raise another exception need
                # to be handled here.
                #
                # Example: If response.status_code == 401 and not
                #          self.quit_on_failed_retry, then refresh_token() is
                #          called. Before calling this method we are setting
                #          self.quit_on_failed_retry to True to prevent
                #          infinite loops. However, if another 401 occurs and
                #          we are still receiving an "AUTHORIZED" error, the
                #          error handler raises an InvalidSession exception to
                #          indicate that the session is no longer valid and the
                #          cache needs to be reset.
                #          If the InvalidSession wouldn't be caught here, it
                #          would only be caught as a general Exception. This
                #          would make it impossible to handle InvalidSession at
                #          a higher level (e.g. run_safely() in executor.py).
                except (AuthorizationError, InvalidSession):
                    raise
                except Exception:
                    return True, None

        # Captcha triggered, e.g. by too many requests wth low delays
        elif (
            response.status_code == 403
            and "geo.captcha-delivery.com" in response.text
        ):
            # 1. Try: Hardcoded delay
            sleep(1)
            response = self.session.send(request)

            # 2. Try: Requesting Datadome cookie from Datadome solver
            if response.status_code == 403 and request.url:
                self.fetch_datadome_cookie()
                self._update_prepared_request(request)
                response = self.session.send(request)

            # 3. Try: Solve the Datadome captcha using CapSolver
            # IMPORTANT: This should only be done at login to prevent high
            # amounts of solves (e.g. when monitoring with low delays).
            # IMPORTANT: This check raises an AuthorizationError if the
            # received Datadome cookie does not work.
            capsolver_api_key = self._config.settings.solver.capsolver_api_key
            proxy = self._config.settings.account.proxy
            if (
                response.status_code == 403
                and response.url == Endpoints.AUTH_BY_EMAIL
                and capsolver_api_key
                and proxy
            ):
                captcha_url = response.json()["url"]
                captcha_solution = solve_datadome(
                    capsolver_api_key=capsolver_api_key,
                    website_url=Endpoints.AUTH_BY_EMAIL,
                    captcha_url=captcha_url,
                    proxy=proxy,
                )
                self.session.cookies.set(
                    name="datadome",
                    value="".join(captcha_solution["cookie"].split("=")[1:]),
                    domain=".toogoodtogo.com",
                    path="/",
                    secure=True,
                )
                self._config.save_datadome_cookie(self.session.cookies)
                self._update_prepared_request(request)
                response = self.session.send(request)
                if response.status_code == 403:
                    raise AuthorizationError(
                        "Failed to solve the Datadome captcha using CapSolver."
                        " Please try again later."
                    )

            # Check if retry was successful
            if response.status_code in (
                requests.codes.OK,
                requests.codes.CREATED,
                requests.codes.ACCEPTED,
                requests.codes.NO_CONTENT,
            ):
                return False, response

            # Handle block after too many failed login attempts
            elif (
                response.status_code == 403
                and request.url == Endpoints.REFRESH_TOKEN
                and "geo.captcha-delivery.com" in response.text
            ):
                raise AuthorizationError(
                    "Too many failed login attempts. Please try again later."
                )

            # Handle 'Too Many Requests' errors
            # This can happen if the monitoring delay is too low and requesting
            # a new Datadome cookie doesn't lift this ban
            elif (
                response.status_code == 403
                and "geo.captcha-delivery.com" in response.text
            ):
                raise TooManyRequests()

            else:
                return True, response

        return False, None

    def _set_bearer_token(self, access_token: str) -> None:
        """
        Sets the Authorization header for the current session.

        Args:
            access_token (str): Access token to use for authentication.
        """
        self.session.headers.update(
            {
                "Authorization": f"Bearer {access_token}",
            }
        )

    def fetch_datadome_cookie(self) -> None:
        """
        Requests a Datadome cookie from the internal solver, stores it in the
        current session and saves it to the cache. Retries until the solver
        succeeds when a temporary ban is reported by the solver.

        Raises:
            UnexpectedResponse: If the solver responds with an unexpected
                                status code or payload.
        """
        while True:
            response = self._get(url=DATADOME_SOLVER_URL)

            # Save cookie to session and cache
            if response.status_code == 200:
                cookie = response.json().get("cookie")
                if not cookie:
                    raise UnexpectedResponse(
                        "Failed to retrieve Datadome cookie."
                    )
                self.session.cookies.set(
                    name="datadome",
                    value=cookie,
                    domain=".toogoodtogo.com",
                    path="/",
                    secure=True,
                )
                self._config.save_datadome_cookie(self.session.cookies)
                return

            # Await solver cooldown before retrying
            if response.status_code == 503:
                retry_after = int(response.headers.get("Retry-After", 900))
                if self.on_solver_cooldown:
                    self.on_solver_cooldown(retry_after)
                else:
                    sleep(retry_after)
                continue

            raise UnexpectedResponse(
                "Failed to retrieve Datadome cookie. Please try again later."
            )

    def refresh_tokens(self, refresh_token: str) -> RefreshTokenResult:
        """
        Refreshes the session tokens.
        A refresh is required if the access tokens ttl has expired. If no
        tokens are set the method returns without doing anything.

        Args:
            refresh_token (str): Refresh token to use.

        Returns:
            RefreshTokenResult: New session tokens.
        """
        data = {"refresh_token": refresh_token}
        response = self._post(url=Endpoints.REFRESH_TOKEN, json=data)
        return response.json()

    def on_startup(self) -> OnStartupResult:
        """
        Sends a request to the onStartup endpoint. This can be used to retrieve
        general data about the user, app and user settings, orders and more.

        Returns:
            OnStartupResult: Result of the request.
        """
        response = self._post(url=Endpoints.ON_STARTUP)
        return response.json()

    def initiate_login(
        self,
        device_type: str,
        email: str,
    ) -> (
        AuthByEmailLoginResult
        | AuthByEmailRegistrationResult
        | DatadomeCaptchaResult
    ):
        """
        Initiates the login process by requesting an email verification code.

        Args:
            device_type (str): Device type to use, e.g. 'ANDROID'.
            email (str): Email address of the account to log in.

        Returns:
            AuthByEmailLoginResult |
            AuthByEmailRegistrationResult |
            DatadomeCaptchaResult: Result of the request containing either the
                                   polling_id or the url of the Datadome
                                   captcha.
        """
        data = {
            "device_type": device_type,
            "email": email,
        }
        response = self._post(url=Endpoints.AUTH_BY_EMAIL, json=data)
        return response.json()

    def initialize_registration(
        self,
        device_type: str,
        email: str,
        country_id: str,
    ) -> SignUpByEmailResult:
        """
        Initiates the registration process by requesting an email verification
        code.

        Args:
            device_type (str): Device type to use, e.g. 'ANDROID'.
            email (str): Email address of the account to register.
            country_id (str): ISO 3166-1 alpha-2 country code of the user.

        Returns:
            SignUpByEmailResult: Result of the request containing the session
                                 tokens.
        """
        data = {
            "email": email,
            "name": "",
            "device_type": device_type,
            "newsletter_opt_in": False,
            "push_notification_opt_in": True,
            "country_id": country_id,
            "has_braze_sdk": True,
            "signup_as_charity": False,
        }
        response = self._post(url=Endpoints.SIGN_UP_BY_EMAIL, json=data)
        return response.json()

    def complete_login(
        self,
        device_type: str,
        email: str,
        code: str,
        polling_id: str,
    ) -> AuthByRequestPinResult:
        """
        Completes a pending login process by submitting the email verification
        code.

        Args:
            device_type (str): Device type to use for the login.
            email (str): Email address of the user to login with.
            code (str): Email verification code.
            polling_id (str): Polling ID of the email verification request.

        Returns:
            AuthByRequestPinResult: Session tokens for the logged in user.
        """
        data = {
            "device_type": device_type,
            "email": email,
            "request_pin": code,
            "request_polling_id": polling_id,
        }
        response = self._post(url=Endpoints.AUTH_BY_REQUEST_PIN, json=data)
        return response.json()

    def get_item(
        self,
        latitude: float,
        longitude: float,
        item_id: str,
    ) -> ItemResult:
        """
        Retrieves detailed information for a specific item.

        Args:
            latitude (float): Latitude used as search origin.
            longitude (float): Longitude used as search origin.
            item_id (str): ID of the item to look up.

        Returns:
            ItemResult: Response with item details.
        """
        data = {
            "origin": {
                "latitude": latitude,
                "longitude": longitude,
            }
        }
        response = self._post(
            url=Endpoints.ITEM.format(item_id=item_id),
            json=data,
        )
        return response.json()

    def discover(
        self,
        latitude: float,
        longitude: float,
        radius: int,
        filters: list[str] | None = None,
    ) -> DiscoverResult:
        """
        Retrieves the discover feed for a given location. The response is a
        list of typed buckets (item lists, quick filters, headers, actions)
        instead of a flat item list.

        Args:
            latitude (float): Latitude used as search origin.
            longitude (float): Longitude used as search origin.
            radius (int): Search radius in kilometers.
            filters (list[str] | None, optional): Quick-filter ids to apply.
                                                  Defaults to None.

        Returns:
            DiscoverResult: Bucketed discover feed.
        """
        data = {
            "origin": {
                "latitude": latitude,
                "longitude": longitude,
            },
            "radius": float(radius),
            "supported_buckets": [
                {
                    "type": "ACTION",
                    "display_types": [
                        "RATE_ORDER",
                        "MANUFACTURER",
                        "STORE_REFERRAL",
                        "DELIVERY_TAB",
                        "LOYALTY_CARD_BANNER",
                        "RECIPE_GENERATOR",
                    ],
                },
                {
                    "type": "HEADER",
                    "display_types": [
                        "SOLD_OUT",
                        "ALMOST_SOLD_OUT",
                        "NOTHING_NEARBY",
                        "NOT_LIVE_HERE",
                        "FILTERS_NO_RESULT",
                    ],
                },
                {
                    "type": "ITEM",
                    "display_types": [
                        "FLASH_SALES",
                        "CATEGORY",
                        "CLASSIC",
                        "FAVORITES",
                        "RECOMMENDATIONS",
                        "MANUFACTURER",
                        "DELIVERY_TAB",
                        "RESERVE_AHEAD",
                    ],
                },
                {"type": "FILTER", "display_types": ["QUICK_FILTERS"]},
                {"type": "TILE", "display_types": ["TILES"]},
            ],
            "experimental_group": "DEFAULT",
            "debug_mode": False,
            "is_gps": False,
            "origin_updated": False,
            "filters": filters or [],
        }
        response = self._post(url=Endpoints.DISCOVER, json=data)
        return response.json()

    def discover_bucket(
            self,
            latitude: float,
            longitude: float,
            radius: int,
            filler_type: str,
    ) -> DiscoverBucketResult:
        """
        Retrieves the full list for a given category (e.g. favorites) of the
        discover feed. Gets triggered when the user clicks "See all" in the
        app.

        Automatically handles paging for the "Favorites" category, which is the
        only category that seems to support paging.

        Args:
            latitude (float): Latitude used as search origin.
            longitude (float): Longitude used as search origin.
            radius (int): Search radius in kilometers. Always needed for the
                          request, but not necessarily used for filtering the
                          results (e.g. when fetching all favorites).
            filler_type (str): Category to retrieve, e.g. "Favorites".

        Returns:
            DiscoverBucketResult: All items of the requested category.
        """
        data: dict[str, Any] = {
            "origin": {
                "latitude": latitude,
                "longitude": longitude,
            },
            "radius": float(radius),
            "bucket": {
                "filler_type": filler_type,
            },
            "filters": []
        }

        # Handle favorites differently, as it is the only filler type that
        # seems to support paging
        if filler_type == "Favorites":
            data["paging"] = {
                "page": 0,
                "size": 100
            }
            response = self._post(url=Endpoints.DISCOVER_BUCKET, json=data)
            favorites = response.json()

            # Iterate through all pages
            while (
                len(
                    favorites.get("mobile_bucket", {}).get("items", [])
                ) == 100
            ):
                sleep(1)  # to prevent rate limiting
                data["paging"]["page"] += 1
                response = self._post(url=Endpoints.DISCOVER_BUCKET, json=data)
                new_favorites = response.json()
                favorites["mobile_bucket"]["items"].extend(
                    new_favorites.get("mobile_bucket", {}).get("items", [])
                )
            return favorites

        else:
            response = self._post(url=Endpoints.DISCOVER_BUCKET, json=data)
            return response.json()

    def get_store(
        self,
        latitude: float,
        longitude: float,
        store_id: str,
    ) -> StoreResult:
        """
        Retrieves a store with all of its items and their current stock.

        Args:
            latitude (float): Latitude used as search origin.
            longitude (float): Longitude used as search origin.
            store_id (str): ID of the store to look up.

        Returns:
            StoreResult: Response with the store details and its items.
        """
        data = {
            "origin": {
                "latitude": latitude,
                "longitude": longitude,
            }
        }
        response = self._post(
            url=Endpoints.STORE.format(store_id=store_id),
            json=data,
        )
        return response.json()

    def get_favorites(
        self,
        latitude: float,
        longitude: float,
        page: int = 0,
        size: int = 25,
    ) -> FavoritesResult:
        """
        Retrieves the user's favorite items as a paged list.

        Args:
            latitude (float): Latitude used as search origin.
            longitude (float): Longitude used as search origin.
            page (int, optional): Zero-based page number. Defaults to 0.
            size (int, optional): Number of items per page. Defaults to 25.

        Returns:
            FavoritesResult: Paged list of favorite items.
        """
        data = {
            "origin": {
                "latitude": latitude,
                "longitude": longitude,
            },
            "paging": {
                "page": page,
                "size": size,
            },
        }
        response = self._post(url=Endpoints.FAVORITES, json=data)
        return response.json()

    def create_order(self, item_id: str, count: int = 1) -> CreateOrderResult:
        """
        Creates a new order reservation for an item.

        Args:
            item_id (str): Item ID to reserve.
            count (int, optional): Number of item units to reserve.
                                   Defaults to 1.

        Returns:
            CreateOrderResult: Details of the created order.
        """
        data = {"item_count": count}
        response = self._post(
            url=Endpoints.ORDER_CREATE.format(item_id=item_id),
            json=data,
        )
        return response.json()

    def pay_order(
        self,
        checkout_attempt_id: str,
        encrypted_card_number: str,
        encrypted_expiry_month: str,
        encrypted_expiry_year: str,
        encrypted_security_code: str,
        brand: str,
        code: str,
        decimals: int,
        minor_units: int,
        order_id: str,
    ) -> PayOrderResult:
        """
        Initiates the payment process for an order.

        Args:
            checkout_attempt_id (str): ID of the checkout attempt.
            encrypted_card_number (str): Encrypted card number.
            encrypted_expiry_month (str): Encrypted expiry month.
            encrypted_expiry_year (str): Encrypted expiry year.
            encrypted_security_code (str): Encrypted security code.
            brand (str): Brand of the card.
            code (str): 3-letter ISO 4217 currency code.
            decimals (int): Number of decimal places in the minor unit.
            minor_units (int): Payment amount in minor units.
            order_id (str): ID of the order.

        Returns:
            PayOrderResult: Details of the initiated payment.
        """
        sdk_data_dict = {
            "schemaVersion": 1,
            "analytics": {"checkoutAttemptId": checkout_attempt_id},
            "authentication": {"threeDS2SdkVersion": THREE_DS2_SDK_VERSION},
            "createdAt": int(time() * 1000),
            "supportNativeRedirect": True,
        }
        sdk_data = base64.b64encode(
            json.dumps(sdk_data_dict, separators=(",", ":")).encode("utf-8")
        ).decode("utf-8")
        inner_payload = {
            "type": "scheme",
            "checkoutAttemptId": checkout_attempt_id,
            "sdkData": sdk_data,
            "encryptedCardNumber": encrypted_card_number,
            "encryptedExpiryMonth": encrypted_expiry_month,
            "encryptedExpiryYear": encrypted_expiry_year,
            "encryptedSecurityCode": encrypted_security_code,
            "brand": brand,
            "threeDS2SdkVersion": THREE_DS2_SDK_VERSION,
        }
        data = {
            "authorizations": [
                {
                    "authorization_payload": {
                        "save_payment_method": False,
                        "payment_type": "CREDITCARD",
                        "type": "adyenAuthorizationPayload",
                        "payload": json.dumps(inner_payload),
                    },
                    "payment_provider": "ADYEN",
                    "return_url": "adyencheckout://com.app.tgtg.itemview",
                    "amount": {
                        "code": code,
                        "decimals": decimals,
                        "minor_units": minor_units,
                    },
                }
            ]
        }
        response = self._post(
            url=Endpoints.ORDER_PAY.format(order_id=order_id),
            json=data,
        )
        return response.json()

    def abort_order(self, order_id: str) -> AbortOrderResult:
        """
        Aborts a reserved order that has not been paid yet. This releases the
        reserved item immediately instead of waiting for the reservation to
        expire.

        Args:
            order_id (str): ID of the order to abort.

        Returns:
            AbortOrderResult: Result of the abort request.
        """
        data = {"cancel_reason_id": "1"}
        response = self._post(
            url=Endpoints.ORDER_ABORT.format(order_id=order_id),
            json=data,
        )
        return response.json()

    def cancel_order(self, order_id: str) -> CancelOrderResult:
        """
        Cancels an active order.

        Args:
            order_id (str): ID of the order to cancel.

        Returns:
            CancelOrderResult: Details of the cancelled order.
        """
        data = {"cancel_reason_id": "1"}
        response = self._post(
            url=Endpoints.ORDER_CANCEL.format(order_id=order_id),
            json=data,
        )
        return response.json()

    def get_order_status(self, order_id: str) -> OrderStatusResult | Error:
        """
        Retrieves the current status of an order.

        Args:
            order_id (str): ID of the order to inspect.

        Returns:
            OrderStatusResult | Error: Current order status or a generic error
                                       response.
        """
        response = self._post(
            url=Endpoints.ORDER_STATUS.format(order_id=order_id),
        )
        return response.json()

    def get_active_orders(self) -> OrdersActiveResult:
        """
        Retrieves all active orders for the current user.

        Returns:
            OrdersActiveResult: Active orders in the user's account.
        """
        response = self._post(
            url=Endpoints.ORDERS_ACTIVE,
        )
        return response.json()

    def get_payment_status(self, payment_id: str) -> PaymentResult:
        """
        Retrieves the current status of a payment.

        Args:
            payment_id (str): ID of the payment to inspect.

        Returns:
            PaymentResult: Details of the payment.
        """
        response = self._post(
            url=Endpoints.PAYMENT.format(payment_id=payment_id),
        )
        return response.json()

    def submit_additional_authorization(
        self,
        payment_id: str,
        authorisation_token: str,
    ) -> PaymentAdditionalAuthorizationResult:
        """
        Submits additional 3DS authorization data for a payment. This notifies
        the server that the payment has been completed.

        Args:
            payment_id (str): ID of the payment.
            authorisation_token (str): Authorisation token of the completed
                                       payment.

        Returns:
            PaymentAdditionalAuthorizationResult: Response of the additional
                                                  authorization submission.
        """
        three_ds_result = {
            "transStatus": "Y",
            "authorisationToken": authorisation_token,
        }
        data = {
            "payment_provider": "ADYEN",
            "payload": {
                "save_payment_method": True,
                "type": "adyenAdditionalAuthorizationPayload",
                "details_payload": json.dumps(
                    {
                        "threeDSResult": base64.b64encode(
                            json.dumps(
                                three_ds_result,
                                separators=(",", ":"),
                                ensure_ascii=False,
                            ).encode()
                        ).decode()
                    }
                ),
            },
        }
        response = self._post(
            url=Endpoints.PAYMENT_ADDITIONAL_AUTHORIZATION.format(
                payment_id=payment_id
            ),
            json=data,
        )
        return response.json()

import httpx


class AlpacaClient:
    def __init__(
        self,
        api_key: str,
        secret_key: str,
        transport: httpx.BaseTransport | None = None,
    ):
        self.base_url = "https://data.alpaca.markets/v2/"
        self._api_key = api_key
        self._secret_key = secret_key

        self._client = httpx.Client(
            base_url=self.base_url,
            headers=self._build_headers(),
            timeout=30.0,
            transport=transport,
        )

    def _build_headers(self) -> dict[str, str]:
        return {
            "APCA-API-KEY-ID": self._api_key,
            "APCA-API-SECRET-KEY": self._secret_key,
        }

    def _send_request(self, endpoint: str, params: dict) -> dict:
        response = self._client.get(endpoint, params=params)
        response.raise_for_status()
        return response.json()

    def get_historical_bars(
        self,
        symbols: list[str],
        start_date: str,
        end_date: str,
        timeframe: str = "1Day",
    ) -> dict:
        bars_by_symbol = {symbol: [] for symbol in symbols}

        if not symbols:
            return bars_by_symbol

        params = {
            "symbols": ",".join(symbols),
            "start": start_date,
            "end": end_date,
            "timeframe": timeframe,
            "feed": "sip",
            "adjustment": "raw",
        }

        seen_tokens = set()

        while True:
            payload = self._send_request("stocks/bars", params)

            for symbol, bars in (payload["bars"] or {}).items():
                bars_by_symbol.setdefault(symbol, []).extend(bars)

            token = payload.get("next_page_token")

            if not token:
                break

            if token in seen_tokens:
                raise ValueError("Repeated pagination token")

            seen_tokens.add(token)
            params["page_token"] = token

        return bars_by_symbol

    def close(self) -> None:
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

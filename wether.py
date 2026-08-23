"""A small, friendly weather dashboard powered by Open-Meteo."""

from __future__ import annotations

import json
import threading
import urllib.parse
import urllib.request
from datetime import datetime
import tkinter as tk
from tkinter import messagebox


BG = "#f4f0e8"
INK = "#1f2a2e"
MUTED = "#687477"
PANEL = "#fffdf8"
ACCENT = "#e36b42"
SUN = "#f2b84b"


WEATHER_LABELS = {
	0: ("Clear sky", "☀"),
	1: ("Mainly clear", "🌤"),
	2: ("Partly cloudy", "⛅"),
	3: ("Overcast", "☁"),
	45: ("Foggy", "〰"),
	48: ("Rime fog", "〰"),
	51: ("Light drizzle", "☂"),
	53: ("Drizzle", "☂"),
	55: ("Heavy drizzle", "☂"),
	61: ("Light rain", "☂"),
	63: ("Rain", "☂"),
	65: ("Heavy rain", "☂"),
	71: ("Light snow", "❄"),
	73: ("Snow", "❄"),
	75: ("Heavy snow", "❄"),
	80: ("Rain showers", "☂"),
	81: ("Rain showers", "☂"),
	82: ("Heavy showers", "☂"),
	95: ("Thunderstorm", "ϟ"),
	96: ("Storm with hail", "ϟ"),
	99: ("Storm with hail", "ϟ"),
}


def fetch_json(url: str) -> dict:
	request = urllib.request.Request(url, headers={"User-Agent": "Wether/1.0"})
	with urllib.request.urlopen(request, timeout=10) as response:
		return json.loads(response.read().decode("utf-8"))


def weather_for(place: str) -> tuple[dict, dict]:
	query = urllib.parse.urlencode({"name": place, "count": 1, "language": "en", "format": "json"})
	locations = fetch_json(f"https://geocoding-api.open-meteo.com/v1/search?{query}")
	if not locations.get("results"):
		raise ValueError(f"I couldn't find a place called {place}.")
	location = locations["results"][0]
	params = urllib.parse.urlencode({
		"latitude": location["latitude"], "longitude": location["longitude"],
		"current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
		"daily": "weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset",
		"temperature_unit": "fahrenheit", "wind_speed_unit": "mph", "timezone": "auto",
		"forecast_days": 7,
	})
	return location, fetch_json(f"https://api.open-meteo.com/v1/forecast?{params}")


class WetherApp(tk.Tk):
	def __init__(self) -> None:
		super().__init__()
		self.title("Wether | A clearer forecast")
		self.geometry("920x680")
		self.minsize(520, 560)
		self.configure(bg=BG)
		self.current_place = "New York"
		self._build_ui()
		self.bind("<Configure>", self._on_resize)
		self.search_entry.insert(0, self.current_place)
		self.load_weather(self.current_place)

	def _build_ui(self) -> None:
		header = tk.Frame(self, bg=BG)
		header.pack(fill="x", padx=42, pady=(32, 22))
		self.header = header
		self.brand_label = tk.Label(header, text="WETHER", bg=BG, fg=INK, font=("Georgia", 26, "bold"))
		self.tagline_label = tk.Label(header, text="weather, with room to breathe", bg=BG, fg=MUTED, font=("Segoe UI", 11))
		self.search_entry = tk.Entry(header, bg=PANEL, fg=INK, relief="flat", font=("Segoe UI", 12), insertbackground=INK)
		self.search_entry.bind("<Return>", lambda _event: self.load_weather(self.search_entry.get()))
		self.search_button = tk.Button(header, text="Search", command=lambda: self.load_weather(self.search_entry.get()), bg=ACCENT, fg="white", relief="flat", padx=18, pady=9, font=("Segoe UI", 10, "bold"), cursor="hand2")
		self._layout_header(920)

		self.status = tk.Label(self, text="Looking outside...", bg=BG, fg=MUTED, font=("Segoe UI", 10))
		self.status.pack(anchor="w", padx=42)

		self.content = tk.Frame(self, bg=BG)
		self.content.pack(fill="both", expand=True, padx=42, pady=16)
		self.hero = tk.Frame(self.content, bg=INK, padx=30, pady=26)
		self.hero.pack(fill="x")
		self.place_label = tk.Label(self.hero, text="", bg=INK, fg="white", font=("Segoe UI", 15, "bold"))
		self.place_label.pack(anchor="w")
		self.date_label = tk.Label(self.hero, text="", bg=INK, fg="#b5c0bd", font=("Segoe UI", 10))
		self.date_label.pack(anchor="w", pady=(3, 14))
		self.temp_label = tk.Label(self.hero, text="", bg=INK, fg="white", font=("Georgia", 64, "bold"))
		self.temp_label.pack(side="left")
		self.condition_label = tk.Label(self.hero, text="", bg=INK, fg="#e8d8b6", font=("Segoe UI", 14))
		self.condition_label.pack(side="left", padx=22, pady=(15, 0))
		self.detail_label = tk.Label(self.hero, text="", justify="left", bg=INK, fg="#b5c0bd", font=("Segoe UI", 10), anchor="e")
		self.detail_label.pack(side="right", pady=(18, 0))

		tk.Label(self.content, text="NEXT 6 DAYS", bg=BG, fg=MUTED, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(25, 10))
		self.forecast = tk.Frame(self.content, bg=BG)
		self.forecast.pack(fill="x")
		self.cards: list[tk.Frame] = []
		for index in range(6):
			card = tk.Frame(self.forecast, bg=PANEL, padx=14, pady=16)
			card.grid(row=0, column=index, sticky="nsew", padx=(0, 8), pady=(0, 8))
			labels = [tk.Label(card, bg=PANEL, fg=INK, font=("Segoe UI", 10)), tk.Label(card, bg=PANEL, fg=SUN, font=("Segoe UI", 23)), tk.Label(card, bg=PANEL, fg=INK, font=("Georgia", 13, "bold")), tk.Label(card, bg=PANEL, fg=MUTED, font=("Segoe UI", 9))]
			for label in labels:
				label.pack(anchor="w", pady=2)
			self.cards.append(card)
		self._card_columns = 6

	def _layout_header(self, width: int) -> None:
		for widget in (self.brand_label, self.tagline_label, self.search_entry, self.search_button):
			widget.grid_forget()
		for column in range(4):
			self.header.grid_columnconfigure(column, weight=0)
		if width < 760:
			self.header.grid_columnconfigure(2, weight=1)
			self.brand_label.grid(row=0, column=0, sticky="w")
			self.search_button.grid(row=0, column=3, sticky="e", padx=(8, 0))
			self.tagline_label.grid(row=1, column=0, columnspan=4, sticky="w", pady=(3, 8))
			self.search_entry.grid(row=0, column=2, sticky="ew", padx=(8, 0), ipady=9)
		else:
			self.header.grid_columnconfigure(1, weight=1)
			self.brand_label.grid(row=0, column=0, sticky="w")
			self.tagline_label.grid(row=0, column=1, sticky="w", padx=16, pady=(7, 0))
			self.search_button.grid(row=0, column=2, sticky="e", padx=(8, 0))
			self.search_entry.grid(row=0, column=3, sticky="ew", padx=(10, 0), ipady=9)

	def _layout_cards(self, width: int) -> None:
		columns = 3 if width < 760 else 6
		if columns == self._card_columns:
			return
		self._card_columns = columns
		for index, card in enumerate(self.cards):
			card.grid_forget()
			card.grid(row=index // columns, column=index % columns, sticky="nsew", padx=(0, 8), pady=(0, 8))
		for column in range(columns):
			self.forecast.grid_columnconfigure(column, weight=1)

	def _on_resize(self, event: tk.Event) -> None:
		if event.widget is self:
			self._layout_header(event.width)
			self._layout_cards(event.width - 84)

	def load_weather(self, place: str) -> None:
		place = place.strip()
		if not place:
			return
		self.status.config(text=f"Checking the sky above {place}...")
		threading.Thread(target=self._load_worker, args=(place,), daemon=True).start()

	def _load_worker(self, place: str) -> None:
		try:
			location, data = weather_for(place)
			self.after(0, lambda: self.render_weather(location, data))
		except Exception as error:
			self.after(0, lambda: self.show_error(str(error)))

	def render_weather(self, location: dict, data: dict) -> None:
		current = data["current"]
		daily = data["daily"]
		name = location["name"]
		region = location.get("admin1") or location.get("country", "")
		condition, icon = WEATHER_LABELS.get(current["weather_code"], ("Changeable", "◌"))
		self.current_place = name
		self.place_label.config(text=f"{name}, {region}")
		self.date_label.config(text=datetime.now().strftime("%A, %B %d") + "  •  live from Open-Meteo")
		self.temp_label.config(text=f"{round(current['temperature_2m'])}°")
		self.condition_label.config(text=f"{icon}  {condition}")
		self.detail_label.config(text=f"Feels like {round(current['apparent_temperature'])}°\nHumidity {current['relative_humidity_2m']}%\nWind {round(current['wind_speed_10m'])} mph")
		for index, card in enumerate(self.cards):
			day = datetime.fromisoformat(daily["time"][index]).strftime("%a")
			label, day_icon = WEATHER_LABELS.get(daily["weather_code"][index], ("Variable", "◌"))
			values = (day, day_icon, f"{round(daily['temperature_2m_max'][index])}° / {round(daily['temperature_2m_min'][index])}°", label)
			for child, value in zip(card.winfo_children(), values):
				child.config(text=value)
		self.status.config(text="Updated just now")

	def show_error(self, error: str) -> None:
		self.status.config(text="Weather update unavailable")
		messagebox.showerror("Could not load weather", error)


if __name__ == "__main__":
	WetherApp().mainloop()

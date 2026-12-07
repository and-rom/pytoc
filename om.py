#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
import requests
from datetime import datetime, timedelta
import json

logger = logging.getLogger(__name__)

WMO_CODES = {
    0: ('Clear sky', 'ясно', '01d'),
    1: ('Mainly clear', 'преимущественно ясно', '02d'),
    2: ('Partly cloudy', 'переменная облачность', '03d'),
    3: ('Overcast', 'пасмурно', '04d'),
    45: ('Fog', 'туман', '50d'),
    48: ('Depositing rime fog', 'изморозь', '50d'),
    51: ('Light drizzle', 'слабая морось', '09d'),
    53: ('Moderate drizzle', 'умеренная морось', '09d'),
    55: ('Dense drizzle', 'сильная морось', '09d'),
    56: ('Light freezing drizzle', 'слабая переохлаждённая морось', '09d'),
    57: ('Dense freezing drizzle', 'сильная переохлаждённая морось', '09d'),
    61: ('Rain', 'небольшой дождь', '10d'),
    63: ('Rain', 'умеренный дождь', '10d'),
    65: ('Rain', 'сильный дождь', '10d'),
    66: ('Light freezing rain', 'небольшой ледяной дождь', '13d'),
    67: ('Heavy freezing rain', 'сильный ледяной дождь', '13d'),
    71: ('Snow', 'небольшой снег', '13d'),
    73: ('Snow', 'умеренный снег', '13d'),
    75: ('Snow', 'сильный снег', '13d'),
    77: ('Snow', 'снежные зерна', '13d'),
    80: ('Rain', 'небольшой ливень', '09d'),
    81: ('Rain', 'умеренный ливень', '09d'),
    82: ('Rain', 'сильный ливень', '09d'),
    85: ('Snow', 'небольшой снегопад', '13d'),
    86: ('Snow', 'сильный снегопад', '13d'),
    95: ('Thunderstorm', 'гроза', '11d'),
    96: ('Thunderstorm', 'гроза с небольшим градом', '11d'),
    97: ('Heavy thunderstorm', 'сильная гроза', '11d'),
    99: ('Thunderstorm', 'гроза с сильным градом', '11d'),
}

class OM:

    @staticmethod
    def __get_daypart(date):
        hour = int(date.strftime('%-H'))
        if 0 <= hour < 6:
            return 'n'
        if 6 <= hour < 12:
            return 'm'
        if 12 <= hour < 18:
            return 'd'
        if 18 <= hour <= 23:
            return 'e'

    @staticmethod
    def __most_common(lst):
        return max(set(lst), key=lst.count) if lst else None

    @staticmethod
    def __average(lst):
        return sum(lst) / len(lst) if lst else 0

    @staticmethod
    def __add_sign(num):
        return f'+{num}' if num > 0 else str(num)

    def get_forecast(self, coord):
        payload = {
            'latitude': coord[0],
            'longitude': coord[1],
            'hourly': 'temperature_2m,relative_humidity_2m,surface_pressure,wind_speed_10m,wind_direction_10m,weather_code',
            'wind_speed_unit': 'ms',
            'timeformat': 'unixtime',
            'timezone': 'auto',
            'forecast_days': 2
        }
        try:
            response = requests.get('https://api.open-meteo.com/v1/forecast', params=payload, timeout=(10,30))
        except Exception as e:
            logger.error(f'Error getting weather forecast data: {e}')
            return {}
        else:
            weather_data = response.json()
            logger.info('Weather forecast data received successfully')

        now = datetime.now()
        until = now + timedelta(hours=23)

        summary = {
            'order': [],
            'parts': {
                'n': {'temp': [], 'humidity': [], 'pressure': [], 'wind_speed': [], 'wind_deg': [], 'cast': [], 'description': [], 'code': [], 'icon': []},
                'm': {'temp': [], 'humidity': [], 'pressure': [], 'wind_speed': [], 'wind_deg': [], 'cast': [], 'description': [], 'code': [], 'icon': []},
                'd': {'temp': [], 'humidity': [], 'pressure': [], 'wind_speed': [], 'wind_deg': [], 'cast': [], 'description': [], 'code': [], 'icon': []},
                'e': {'temp': [], 'humidity': [], 'pressure': [], 'wind_speed': [], 'wind_deg': [], 'cast': [], 'description': [], 'code': [], 'icon': []}
            }
        }

        hourly = weather_data.get('hourly', {})
        times = hourly.get('time', [])

        for i, ts in enumerate(times):
            date = datetime.fromtimestamp(ts)

            if date < now - timedelta(hours=1):
                continue

            if date <= until:
                day_part = self.__get_daypart(date)
                if day_part not in summary['order']:
                    summary['order'].append(day_part)

                wmo_code = hourly['weather_code'][i]
                cast, desc, icon = WMO_CODES.get(wmo_code, ('Unknown', 'неизвестно', '01d'))

                if day_part == 'n':
                    icon = icon.replace('d', 'n')

                summary['parts'][day_part]['temp'].append(hourly['temperature_2m'][i])
                summary['parts'][day_part]['humidity'].append(hourly['relative_humidity_2m'][i])
                summary['parts'][day_part]['pressure'].append(hourly['surface_pressure'][i])
                summary['parts'][day_part]['wind_speed'].append(hourly['wind_speed_10m'][i])
                summary['parts'][day_part]['wind_deg'].append(hourly['wind_direction_10m'][i])
                summary['parts'][day_part]['cast'].append(cast)
                summary['parts'][day_part]['description'].append(desc)
                summary['parts'][day_part]['code'].append(wmo_code)
                summary['parts'][day_part]['icon'].append(icon)
            else:
                break

        for s_key in summary['parts']:
            if not summary['parts'][s_key]['temp']:
                continue

            for key in summary['parts'][s_key]:
                if key == 'temp':
                    min_t = round(min(summary['parts'][s_key][key]))
                    max_t = round(max(summary['parts'][s_key][key]))
                    if max_t - min_t > 1:
                        summary['parts'][s_key][key] = '{}°..{}°'.format(self.__add_sign(min_t), self.__add_sign(max_t))
                    else:
                        summary['parts'][s_key][key] = '{}°'.format(self.__add_sign(round(self.__average(summary['parts'][s_key][key]))))
                elif key == 'pressure':
                    summary['parts'][s_key][key] = round(self.__average(summary['parts'][s_key][key]) / 1.333)
                elif key == 'wind_speed':
                    summary['parts'][s_key][key] = '{}'.format(round(self.__average(summary['parts'][s_key][key])))
                elif key in ('humidity', 'wind_deg'):
                    summary['parts'][s_key][key] = round(self.__average(summary['parts'][s_key][key]))
                else:
                    summary['parts'][s_key][key] = self.__most_common(summary['parts'][s_key][key])

        return summary

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    om = OM()
    forecast = om.get_forecast(('55.755864', '37.617698'))
    print(json.dumps(forecast, indent=4, sort_keys=True, default=str, ensure_ascii=False))
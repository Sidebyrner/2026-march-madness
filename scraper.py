#!/usr/bin/env python3
"""
March Madness 2026 — Team Stats Scraper

Attempts multiple sources with browser-mimicking headers.
All sites may return 403; falls back to hardcoded data.
Output: team_stats.json (matches TEAM_STATS constant in HTML)

USAGE:
  python3 scraper.py
  python3 scraper.py --output custom_stats.json
  python3 scraper.py --source barttorvik

TO UPDATE HTML:
  1. Run: python3 scraper.py
  2. Open team_stats.json
  3. In march_madness_2026.html, find "const TEAM_STATS = {"
  4. Replace the entire TEAM_STATS constant with the JSON output
  5. Wrap in: const TEAM_STATS = <paste JSON here>;
"""

import json
import time
import random
import argparse
import sys
import re
from pathlib import Path

try:
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
except ImportError:
    print("ERROR: requests not installed. Run: pip3 install requests")
    sys.exit(1)

OUTPUT_FILE = "team_stats.json"
REQUEST_TIMEOUT = 12

HEADER_POOL = [
    {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Cache-Control": "max-age=0",
    },
    {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "DNT": "1",
        "Connection": "keep-alive",
    },
]

# Hardcoded fallback — matches TEAM_STATS in march_madness_2026.html
FALLBACK_DATA = {
    "Duke": {"adjOE": 125.8, "adjDE": 90.4, "tempo": 69.2, "netRank": 2, "quadOne": "8-2", "conference": "ACC", "conferenceAchievement": "ACC Champion", "keyPlayer": "Cameron Boozer", "keyPlayerStat": "22.7 PPG", "strengthOfSchedule": 8, "injuries": "", "region": "east", "seed": 1},
    "Siena": {"adjOE": 104.2, "adjDE": 104.1, "tempo": 68.5, "netRank": 188, "quadOne": "1-8", "conference": "MAAC", "conferenceAchievement": "MAAC Champion", "keyPlayer": "Jackson Stormo", "keyPlayerStat": "16.1 PPG", "strengthOfSchedule": 288, "injuries": "", "region": "east", "seed": 16},
    "Ohio State": {"adjOE": 111.4, "adjDE": 96.6, "tempo": 67.8, "netRank": 36, "quadOne": "3-7", "conference": "Big Ten", "conferenceAchievement": "", "keyPlayer": "Bruce Thornton", "keyPlayerStat": "17.2 PPG", "strengthOfSchedule": 22, "injuries": "", "region": "east", "seed": 8},
    "TCU": {"adjOE": 112.6, "adjDE": 97.1, "tempo": 71.2, "netRank": 39, "quadOne": "3-8", "conference": "Big 12", "conferenceAchievement": "", "keyPlayer": "Vasean Allette", "keyPlayerStat": "16.4 PPG", "strengthOfSchedule": 18, "injuries": "", "region": "east", "seed": 9},
    "St. John's": {"adjOE": 116.2, "adjDE": 94.8, "tempo": 72.1, "netRank": 18, "quadOne": "7-5", "conference": "Big East", "conferenceAchievement": "Big East Champion", "keyPlayer": "Kadary Richmond", "keyPlayerStat": "18.9 PPG", "strengthOfSchedule": 15, "injuries": "", "region": "east", "seed": 5},
    "Northern Iowa": {"adjOE": 108.5, "adjDE": 99.4, "tempo": 64.8, "netRank": 68, "quadOne": "1-5", "conference": "Missouri Valley", "conferenceAchievement": "MVC Champion", "keyPlayer": "Bowen Born", "keyPlayerStat": "18.1 PPG", "strengthOfSchedule": 102, "injuries": "", "region": "east", "seed": 12},
    "Kansas": {"adjOE": 119.6, "adjDE": 91.8, "tempo": 67.5, "netRank": 12, "quadOne": "8-8", "conference": "Big 12", "conferenceAchievement": "", "keyPlayer": "Hunter Dickinson", "keyPlayerStat": "17.8 PPG", "strengthOfSchedule": 11, "injuries": "", "region": "east", "seed": 4},
    "Cal Baptist": {"adjOE": 106.8, "adjDE": 100.8, "tempo": 70.2, "netRank": 82, "quadOne": "0-2", "conference": "WAC", "conferenceAchievement": "WAC Champion", "keyPlayer": "Ethan Frith", "keyPlayerStat": "15.3 PPG", "strengthOfSchedule": 198, "injuries": "", "region": "east", "seed": 13},
    "Louisville": {"adjOE": 114.0, "adjDE": 95.2, "tempo": 69.8, "netRank": 27, "quadOne": "4-6", "conference": "ACC", "conferenceAchievement": "", "keyPlayer": "Chucky Hepburn", "keyPlayerStat": "16.2 PPG", "strengthOfSchedule": 25, "injuries": "", "region": "east", "seed": 6},
    "South Florida": {"adjOE": 110.6, "adjDE": 98.2, "tempo": 70.5, "netRank": 54, "quadOne": "2-5", "conference": "American", "conferenceAchievement": "", "keyPlayer": "Selton Miguel", "keyPlayerStat": "17.5 PPG", "strengthOfSchedule": 55, "injuries": "", "region": "east", "seed": 11},
    "Michigan State": {"adjOE": 120.2, "adjDE": 90.8, "tempo": 66.9, "netRank": 8, "quadOne": "7-4", "conference": "Big Ten", "conferenceAchievement": "", "keyPlayer": "Jaden Akins", "keyPlayerStat": "17.4 PPG", "strengthOfSchedule": 14, "injuries": "", "region": "east", "seed": 3},
    "N. Dakota St.": {"adjOE": 108.9, "adjDE": 101.2, "tempo": 65.5, "netRank": 89, "quadOne": "0-2", "conference": "Summit League", "conferenceAchievement": "Summit Champion", "keyPlayer": "Boden Skunberg", "keyPlayerStat": "14.7 PPG", "strengthOfSchedule": 242, "injuries": "", "region": "east", "seed": 14},
    "UCLA": {"adjOE": 112.8, "adjDE": 97.6, "tempo": 69.2, "netRank": 43, "quadOne": "3-8", "conference": "Big Ten", "conferenceAchievement": "", "keyPlayer": "Dylan Andrews", "keyPlayerStat": "16.8 PPG", "strengthOfSchedule": 20, "injuries": "", "region": "east", "seed": 7},
    "UCF": {"adjOE": 116.1, "adjDE": 97.8, "tempo": 71.8, "netRank": 40, "quadOne": "4-7", "conference": "Big 12", "conferenceAchievement": "", "keyPlayer": "Darius Johnson", "keyPlayerStat": "18.3 PPG", "strengthOfSchedule": 30, "injuries": "", "region": "east", "seed": 10},
    "UConn": {"adjOE": 118.4, "adjDE": 91.2, "tempo": 66.4, "netRank": 10, "quadOne": "9-5", "conference": "Big East", "conferenceAchievement": "", "keyPlayer": "Liam McNeeley", "keyPlayerStat": "17.9 PPG", "strengthOfSchedule": 12, "injuries": "", "region": "east", "seed": 2},
    "Furman": {"adjOE": 107.8, "adjDE": 102.4, "tempo": 68.8, "netRank": 115, "quadOne": "0-3", "conference": "Southern", "conferenceAchievement": "Southern Champion", "keyPlayer": "JP Pegues", "keyPlayerStat": "13.8 PPG", "strengthOfSchedule": 261, "injuries": "", "region": "east", "seed": 15},
    "Arizona": {"adjOE": 124.8, "adjDE": 89.6, "tempo": 70.8, "netRank": 4, "quadOne": "11-2", "conference": "Big 12", "conferenceAchievement": "Big 12 Champion (Reg + Tourney)", "keyPlayer": "Trey Townsend", "keyPlayerStat": "19.4 PPG", "strengthOfSchedule": 5, "injuries": "", "region": "west", "seed": 1},
    "LIU": {"adjOE": 103.8, "adjDE": 105.2, "tempo": 71.5, "netRank": 195, "quadOne": "0-4", "conference": "NEC", "conferenceAchievement": "NEC Champion", "keyPlayer": "Anthony Roberts", "keyPlayerStat": "14.8 PPG", "strengthOfSchedule": 302, "injuries": "", "region": "west", "seed": 16},
    "Villanova": {"adjOE": 110.8, "adjDE": 97.4, "tempo": 67.1, "netRank": 44, "quadOne": "2-8", "conference": "Big East", "conferenceAchievement": "", "keyPlayer": "Eric Dixon", "keyPlayerStat": "16.7 PPG", "strengthOfSchedule": 29, "injuries": "", "region": "west", "seed": 8},
    "Utah State": {"adjOE": 118.2, "adjDE": 97.8, "tempo": 72.4, "netRank": 33, "quadOne": "4-5", "conference": "Mountain West", "conferenceAchievement": "MWC Champion", "keyPlayer": "Great Osobor", "keyPlayerStat": "20.1 PPG", "strengthOfSchedule": 48, "injuries": "", "region": "west", "seed": 9},
    "Wisconsin": {"adjOE": 113.5, "adjDE": 94.5, "tempo": 61.2, "netRank": 24, "quadOne": "4-5", "conference": "Big Ten", "conferenceAchievement": "", "keyPlayer": "John Tonje", "keyPlayerStat": "18.2 PPG", "strengthOfSchedule": 17, "injuries": "", "region": "west", "seed": 5},
    "High Point": {"adjOE": 108.2, "adjDE": 99.8, "tempo": 70.2, "netRank": 76, "quadOne": "0-3", "conference": "Big South", "conferenceAchievement": "Big South Champion", "keyPlayer": "Zane Nickelberry", "keyPlayerStat": "17.8 PPG", "strengthOfSchedule": 212, "injuries": "", "region": "west", "seed": 12},
    "Arkansas": {"adjOE": 119.2, "adjDE": 93.8, "tempo": 72.8, "netRank": 15, "quadOne": "7-6", "conference": "SEC", "conferenceAchievement": "SEC Tourney Finalist", "keyPlayer": "Adou Thiero", "keyPlayerStat": "18.6 PPG", "strengthOfSchedule": 13, "injuries": "", "region": "west", "seed": 4},
    "Hawaii": {"adjOE": 107.2, "adjDE": 101.6, "tempo": 68.4, "netRank": 90, "quadOne": "0-3", "conference": "Big West", "conferenceAchievement": "Big West Champion", "keyPlayer": "JoJo Walker", "keyPlayerStat": "18.4 PPG", "strengthOfSchedule": 177, "injuries": "Long travel schedule fatigue", "region": "west", "seed": 13},
    "BYU": {"adjOE": 114.6, "adjDE": 96.4, "tempo": 70.5, "netRank": 29, "quadOne": "4-7", "conference": "Big 12", "conferenceAchievement": "", "keyPlayer": "Dallin Hall", "keyPlayerStat": "16.3 PPG", "strengthOfSchedule": 23, "injuries": "Richie Saunders out for season", "region": "west", "seed": 6},
    "Texas/NC State": {"adjOE": 111.2, "adjDE": 97.2, "tempo": 70.8, "netRank": 46, "quadOne": "3-7", "conference": "Big 12/ACC", "conferenceAchievement": "", "keyPlayer": "TBD", "keyPlayerStat": "", "strengthOfSchedule": 35, "injuries": "", "region": "west", "seed": 11},
    "Gonzaga": {"adjOE": 118.4, "adjDE": 93.2, "tempo": 73.5, "netRank": 11, "quadOne": "5-3", "conference": "WCC", "conferenceAchievement": "WCC Champion", "keyPlayer": "Ryan Nembhard", "keyPlayerStat": "19.2 PPG", "strengthOfSchedule": 40, "injuries": "", "region": "west", "seed": 3},
    "Kennesaw St.": {"adjOE": 106.5, "adjDE": 102.8, "tempo": 69.8, "netRank": 102, "quadOne": "0-2", "conference": "ASUN", "conferenceAchievement": "ASUN Champion", "keyPlayer": "Terrell Burden", "keyPlayerStat": "15.9 PPG", "strengthOfSchedule": 271, "injuries": "", "region": "west", "seed": 14},
    "Miami (FL)": {"adjOE": 113.8, "adjDE": 96.8, "tempo": 68.9, "netRank": 38, "quadOne": "5-6", "conference": "ACC", "conferenceAchievement": "", "keyPlayer": "Matthew Cleveland", "keyPlayerStat": "17.1 PPG", "strengthOfSchedule": 27, "injuries": "", "region": "west", "seed": 7},
    "Missouri": {"adjOE": 111.8, "adjDE": 98.2, "tempo": 71.4, "netRank": 47, "quadOne": "2-9", "conference": "SEC", "conferenceAchievement": "", "keyPlayer": "Sean East II", "keyPlayerStat": "16.9 PPG", "strengthOfSchedule": 32, "injuries": "", "region": "west", "seed": 10},
    "Purdue": {"adjOE": 121.4, "adjDE": 92.6, "tempo": 65.8, "netRank": 7, "quadOne": "9-6", "conference": "Big Ten", "conferenceAchievement": "Big Ten Tourney Champion", "keyPlayer": "Braden Smith", "keyPlayerStat": "16.4 PPG, 9.2 APG", "strengthOfSchedule": 9, "injuries": "", "region": "west", "seed": 2},
    "Queens": {"adjOE": 108.4, "adjDE": 103.2, "tempo": 72.1, "netRank": 105, "quadOne": "0-2", "conference": "Big South", "conferenceAchievement": "CAA Champion", "keyPlayer": "Khayri Key", "keyPlayerStat": "15.2 PPG", "strengthOfSchedule": 255, "injuries": "", "region": "west", "seed": 15},
    "Florida": {"adjOE": 122.6, "adjDE": 89.4, "tempo": 68.5, "netRank": 5, "quadOne": "9-4", "conference": "SEC", "conferenceAchievement": "Defending Champion", "keyPlayer": "Walter Clayton Jr.", "keyPlayerStat": "20.1 PPG", "strengthOfSchedule": 7, "injuries": "", "region": "south", "seed": 1},
    "PV A&M/Lehigh": {"adjOE": 103.2, "adjDE": 106.4, "tempo": 69.8, "netRank": 220, "quadOne": "0-5", "conference": "SWAC/Patriot", "conferenceAchievement": "", "keyPlayer": "TBD", "keyPlayerStat": "", "strengthOfSchedule": 310, "injuries": "", "region": "south", "seed": 16},
    "Clemson": {"adjOE": 110.5, "adjDE": 97.8, "tempo": 66.4, "netRank": 48, "quadOne": "2-8", "conference": "ACC", "conferenceAchievement": "", "keyPlayer": "Chase Hunter", "keyPlayerStat": "15.8 PPG", "strengthOfSchedule": 21, "injuries": "", "region": "south", "seed": 8},
    "Iowa": {"adjOE": 116.8, "adjDE": 100.4, "tempo": 74.2, "netRank": 42, "quadOne": "2-8", "conference": "Big Ten", "conferenceAchievement": "", "keyPlayer": "Payton Sandfort", "keyPlayerStat": "17.6 PPG", "strengthOfSchedule": 24, "injuries": "", "region": "south", "seed": 9},
    "Vanderbilt": {"adjOE": 115.8, "adjDE": 95.6, "tempo": 70.2, "netRank": 20, "quadOne": "6-5", "conference": "SEC", "conferenceAchievement": "SEC Tourney Champion", "keyPlayer": "Jason Edwards", "keyPlayerStat": "18.7 PPG", "strengthOfSchedule": 19, "injuries": "", "region": "south", "seed": 5},
    "McNeese": {"adjOE": 109.4, "adjDE": 100.2, "tempo": 70.8, "netRank": 64, "quadOne": "0-2", "conference": "Southland", "conferenceAchievement": "Southland Champion", "keyPlayer": "Harwin Francois", "keyPlayerStat": "17.2 PPG", "strengthOfSchedule": 188, "injuries": "", "region": "south", "seed": 12},
    "Nebraska": {"adjOE": 118.6, "adjDE": 94.2, "tempo": 67.8, "netRank": 16, "quadOne": "6-4", "conference": "Big Ten", "conferenceAchievement": "", "keyPlayer": "Brice Williams", "keyPlayerStat": "19.3 PPG", "strengthOfSchedule": 16, "injuries": "", "region": "south", "seed": 4},
    "Troy": {"adjOE": 107.8, "adjDE": 101.8, "tempo": 71.4, "netRank": 88, "quadOne": "0-3", "conference": "Sun Belt", "conferenceAchievement": "Sun Belt Champion", "keyPlayer": "Nate Thompson", "keyPlayerStat": "15.4 PPG", "strengthOfSchedule": 207, "injuries": "", "region": "south", "seed": 13},
    "North Carolina": {"adjOE": 114.8, "adjDE": 96.2, "tempo": 74.5, "netRank": 25, "quadOne": "4-6", "conference": "ACC", "conferenceAchievement": "", "keyPlayer": "Elliot Cadeau", "keyPlayerStat": "14.9 PPG", "strengthOfSchedule": 26, "injuries": "Caleb Wilson out for season", "region": "south", "seed": 6},
    "VCU": {"adjOE": 112.2, "adjDE": 95.8, "tempo": 71.8, "netRank": 45, "quadOne": "4-5", "conference": "Atlantic 10", "conferenceAchievement": "", "keyPlayer": "Joe Bamisile", "keyPlayerStat": "17.8 PPG", "strengthOfSchedule": 62, "injuries": "", "region": "south", "seed": 11},
    "Illinois": {"adjOE": 127.4, "adjDE": 93.8, "tempo": 73.2, "netRank": 9, "quadOne": "6-6", "conference": "Big Ten", "conferenceAchievement": "", "keyPlayer": "Keaton Wagler", "keyPlayerStat": "18.4 PPG", "strengthOfSchedule": 10, "injuries": "", "region": "south", "seed": 3},
    "Penn": {"adjOE": 108.6, "adjDE": 101.8, "tempo": 68.8, "netRank": 96, "quadOne": "0-3", "conference": "Ivy", "conferenceAchievement": "Ivy Champion", "keyPlayer": "TJ Power", "keyPlayerStat": "18.7 PPG", "strengthOfSchedule": 148, "injuries": "", "region": "south", "seed": 14},
    "Saint Mary's": {"adjOE": 113.2, "adjDE": 95.2, "tempo": 62.8, "netRank": 32, "quadOne": "3-4", "conference": "WCC", "conferenceAchievement": "WCC Tourney Champion", "keyPlayer": "Augustas Marciulionis", "keyPlayerStat": "16.4 PPG", "strengthOfSchedule": 44, "injuries": "", "region": "south", "seed": 7},
    "Texas A&M": {"adjOE": 111.6, "adjDE": 95.4, "tempo": 63.5, "netRank": 49, "quadOne": "2-8", "conference": "SEC", "conferenceAchievement": "", "keyPlayer": "Wade Taylor IV", "keyPlayerStat": "17.3 PPG", "strengthOfSchedule": 28, "injuries": "", "region": "south", "seed": 10},
    "Houston": {"adjOE": 118.8, "adjDE": 89.8, "tempo": 65.2, "netRank": 6, "quadOne": "8-4", "conference": "Big 12", "conferenceAchievement": "", "keyPlayer": "Kingston Flemmings", "keyPlayerStat": "21.4 PPG", "strengthOfSchedule": 6, "injuries": "", "region": "south", "seed": 2},
    "Idaho": {"adjOE": 107.4, "adjDE": 103.6, "tempo": 70.5, "netRank": 112, "quadOne": "0-2", "conference": "Big Sky", "conferenceAchievement": "Big Sky Champion", "keyPlayer": "Mikey Howell", "keyPlayerStat": "14.1 PPG", "strengthOfSchedule": 278, "injuries": "", "region": "south", "seed": 15},
    "Michigan": {"adjOE": 122.2, "adjDE": 89.2, "tempo": 67.5, "netRank": 1, "quadOne": "12-3", "conference": "Big Ten", "conferenceAchievement": "", "keyPlayer": "Yaxel Lendeborg", "keyPlayerStat": "21.8 PPG, 11.2 RPG", "strengthOfSchedule": 4, "injuries": "", "region": "midwest", "seed": 1},
    "UMBC/Howard": {"adjOE": 102.8, "adjDE": 106.8, "tempo": 70.2, "netRank": 232, "quadOne": "0-5", "conference": "AE/MEAC", "conferenceAchievement": "", "keyPlayer": "TBD", "keyPlayerStat": "", "strengthOfSchedule": 298, "injuries": "", "region": "midwest", "seed": 16},
    "Georgia": {"adjOE": 110.2, "adjDE": 98.8, "tempo": 68.9, "netRank": 52, "quadOne": "1-9", "conference": "SEC", "conferenceAchievement": "", "keyPlayer": "RJ Godfrey", "keyPlayerStat": "14.9 PPG", "strengthOfSchedule": 31, "injuries": "", "region": "midwest", "seed": 8},
    "Saint Louis": {"adjOE": 112.4, "adjDE": 97.6, "tempo": 68.2, "netRank": 44, "quadOne": "3-6", "conference": "Atlantic 10", "conferenceAchievement": "A-10 Champion", "keyPlayer": "Demarius Jacobs", "keyPlayerStat": "16.7 PPG", "strengthOfSchedule": 67, "injuries": "", "region": "midwest", "seed": 9},
    "Texas Tech": {"adjOE": 114.8, "adjDE": 93.6, "tempo": 68.8, "netRank": 22, "quadOne": "5-6", "conference": "Big 12", "conferenceAchievement": "", "keyPlayer": "Chance McMillian", "keyPlayerStat": "14.8 PPG", "strengthOfSchedule": 33, "injuries": "Multiple star players injured", "region": "midwest", "seed": 5},
    "Akron": {"adjOE": 111.8, "adjDE": 99.2, "tempo": 71.2, "netRank": 55, "quadOne": "1-4", "conference": "MAC", "conferenceAchievement": "MAC Champion", "keyPlayer": "Enrique Freeman", "keyPlayerStat": "18.5 PPG", "strengthOfSchedule": 118, "injuries": "", "region": "midwest", "seed": 12},
    "Alabama": {"adjOE": 126.8, "adjDE": 96.5, "tempo": 76.4, "netRank": 14, "quadOne": "5-7", "conference": "SEC", "conferenceAchievement": "", "keyPlayer": "LaBaron Philo", "keyPlayerStat": "19.7 PPG", "strengthOfSchedule": 16, "injuries": "", "region": "midwest", "seed": 4},
    "Hofstra": {"adjOE": 108.2, "adjDE": 101.4, "tempo": 71.8, "netRank": 80, "quadOne": "0-2", "conference": "CAA", "conferenceAchievement": "CAA Champion", "keyPlayer": "Jalen Ray", "keyPlayerStat": "16.2 PPG", "strengthOfSchedule": 224, "injuries": "", "region": "midwest", "seed": 13},
    "Tennessee": {"adjOE": 113.6, "adjDE": 94.2, "tempo": 66.5, "netRank": 28, "quadOne": "4-8", "conference": "SEC", "conferenceAchievement": "", "keyPlayer": "Chaz Lanier", "keyPlayerStat": "18.3 PPG", "strengthOfSchedule": 20, "injuries": "", "region": "midwest", "seed": 6},
    "SMU/Miami(OH)": {"adjOE": 111.4, "adjDE": 97.8, "tempo": 69.8, "netRank": 51, "quadOne": "3-7", "conference": "ACC/MAC", "conferenceAchievement": "", "keyPlayer": "Boopie Miller", "keyPlayerStat": "19.4 PPG", "strengthOfSchedule": 38, "injuries": "", "region": "midwest", "seed": 11},
    "Virginia": {"adjOE": 115.2, "adjDE": 90.2, "tempo": 59.8, "netRank": 13, "quadOne": "9-5", "conference": "ACC", "conferenceAchievement": "", "keyPlayer": "Blake Buchanan", "keyPlayerStat": "16.1 PPG", "strengthOfSchedule": 36, "injuries": "", "region": "midwest", "seed": 3},
    "Wright State": {"adjOE": 107.2, "adjDE": 102.6, "tempo": 70.5, "netRank": 110, "quadOne": "0-2", "conference": "Horizon", "conferenceAchievement": "Horizon Champion", "keyPlayer": "Trey Calvin", "keyPlayerStat": "14.3 PPG", "strengthOfSchedule": 249, "injuries": "", "region": "midwest", "seed": 14},
    "Kentucky": {"adjOE": 112.4, "adjDE": 97.2, "tempo": 70.8, "netRank": 46, "quadOne": "3-8", "conference": "SEC", "conferenceAchievement": "", "keyPlayer": "Otega Oweh", "keyPlayerStat": "17.2 PPG", "strengthOfSchedule": 34, "injuries": "", "region": "midwest", "seed": 7},
    "Santa Clara": {"adjOE": 116.4, "adjDE": 100.2, "tempo": 74.8, "netRank": 41, "quadOne": "2-4", "conference": "WCC", "conferenceAchievement": "", "keyPlayer": "Carlos Stewart", "keyPlayerStat": "20.3 PPG", "strengthOfSchedule": 79, "injuries": "", "region": "midwest", "seed": 10},
    "Iowa State": {"adjOE": 119.8, "adjDE": 91.8, "tempo": 69.5, "netRank": 6, "quadOne": "9-5", "conference": "Big 12", "conferenceAchievement": "", "keyPlayer": "Curtis Jones", "keyPlayerStat": "18.1 PPG", "strengthOfSchedule": 8, "injuries": "", "region": "midwest", "seed": 2},
    "Tennessee St.": {"adjOE": 106.8, "adjDE": 104.2, "tempo": 71.5, "netRank": 130, "quadOne": "0-2", "conference": "OVC", "conferenceAchievement": "SWAC Champion", "keyPlayer": "Carlos Paez", "keyPlayerStat": "14.6 PPG", "strengthOfSchedule": 284, "injuries": "", "region": "midwest", "seed": 15},
}


def make_session():
    """Creates a requests Session with retry logic and random headers."""
    session = requests.Session()
    retry = Retry(total=2, backoff_factor=1.0, status_forcelist=[429, 500, 502, 503, 504])
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update(random.choice(HEADER_POOL))
    return session


def fetch_barttorvik(session):
    """Try barttorvik.com JSON API for team efficiency data."""
    url = "https://barttorvik.com/trank.php"
    params = {"year": 2026, "json": 1}
    try:
        resp = session.get(url, params=params, timeout=REQUEST_TIMEOUT)
        if resp.status_code == 403:
            print("  [barttorvik] 403 Forbidden - bot detection active")
            return None
        if resp.status_code != 200:
            print(f"  [barttorvik] HTTP {resp.status_code}")
            return None
        data = resp.json()
        result = {}
        for row in data:
            team_name = row[1]
            result[team_name] = {
                "adjOE": float(row[4]),
                "adjDE": float(row[5]),
                "tempo": float(row[13]) if len(row) > 13 else 70.0,
                "conference": str(row[2]),
            }
        print(f"  [barttorvik] SUCCESS - {len(result)} teams fetched")
        return result
    except Exception as e:
        print(f"  [barttorvik] Error: {e}")
        return None


def fetch_sports_reference(session):
    """Try sports-reference.com for team ratings."""
    url = "https://www.sports-reference.com/cbb/seasons/men/2026-ratings.html"
    try:
        resp = session.get(url, timeout=REQUEST_TIMEOUT)
        if resp.status_code in (403, 429):
            print(f"  [sports-ref] HTTP {resp.status_code} - blocked")
            return None
        if resp.status_code != 200:
            print(f"  [sports-ref] HTTP {resp.status_code}")
            return None
        html = resp.text
        if "school_name" not in html:
            print("  [sports-ref] Table not found (JS-rendered?)")
            return None
        result = {}
        rows = re.findall(r'<tr[^>]*>.*?</tr>', html, re.DOTALL)
        for row in rows:
            school_match = re.search(r'data-stat="school_name"[^>]*>.*?<a[^>]*>([^<]+)', row)
            oe_match = re.search(r'data-stat="adj_off"[^>]*>([0-9.]+)', row)
            de_match = re.search(r'data-stat="adj_def"[^>]*>([0-9.]+)', row)
            if school_match and oe_match and de_match:
                result[school_match.group(1).strip()] = {
                    "adjOE": float(oe_match.group(1)),
                    "adjDE": float(de_match.group(1)),
                }
        if result:
            print(f"  [sports-ref] SUCCESS - {len(result)} teams parsed")
            return result
        return None
    except Exception as e:
        print(f"  [sports-ref] Error: {e}")
        return None


def fetch_teamrankings(session):
    """Try teamrankings.com for efficiency stats."""
    stats = {}
    for stat_name, url_slug, key in [
        ("adjOE", "adjusted-offensive-efficiency", "adjOE"),
        ("adjDE", "adjusted-defensive-efficiency", "adjDE"),
    ]:
        url = f"https://www.teamrankings.com/ncb/stat/{url_slug}"
        try:
            time.sleep(random.uniform(1.5, 3.0))
            resp = session.get(url, timeout=REQUEST_TIMEOUT)
            if resp.status_code != 200:
                print(f"  [teamrankings] {stat_name} HTTP {resp.status_code}")
                continue
            html = resp.text
            rows = re.findall(r'<tr>\s*<td[^>]*>\d+</td>\s*<td[^>]*>.*?<a[^>]*>([^<]+)</a>.*?<td[^>]*>([0-9.]+)</td>', html, re.DOTALL)
            for team_name, val in rows:
                team_name = team_name.strip()
                if team_name not in stats:
                    stats[team_name] = {}
                stats[team_name][key] = float(val)
        except Exception as e:
            print(f"  [teamrankings] {stat_name} error: {e}")
    if stats:
        print(f"  [teamrankings] SUCCESS - {len(stats)} teams with data")
        return stats
    return None


def merge_scraped_with_fallback(scraped):
    """Merge scraped efficiency data into fallback data structure."""
    output = {}
    for team, meta in FALLBACK_DATA.items():
        entry = dict(meta)
        if scraped and team in scraped:
            for k, v in scraped[team].items():
                if v:
                    entry[k] = v
        elif scraped:
            # Fuzzy match for team name variations
            for scraped_team in scraped:
                if team.lower()[:6] in scraped_team.lower():
                    for k, v in scraped[scraped_team].items():
                        if v:
                            entry[k] = v
                    break
        output[team] = entry
    return output


def main():
    parser = argparse.ArgumentParser(description="Scrape team stats for March Madness 2026")
    parser.add_argument("--output", default=OUTPUT_FILE)
    parser.add_argument("--source", choices=["barttorvik", "sportsref", "teamrankings", "auto"], default="auto")
    args = parser.parse_args()

    print("March Madness 2026 - Stats Scraper")
    print("=" * 40)

    session = make_session()
    scraped = None

    if args.source in ("barttorvik", "auto"):
        print("\nAttempting barttorvik.com...")
        scraped = fetch_barttorvik(session)

    if not scraped and args.source in ("sportsref", "auto"):
        print("\nAttempting sports-reference.com...")
        time.sleep(random.uniform(2, 4))
        scraped = fetch_sports_reference(session)

    if not scraped and args.source in ("teamrankings", "auto"):
        print("\nAttempting teamrankings.com...")
        time.sleep(random.uniform(2, 4))
        scraped = fetch_teamrankings(session)

    if not scraped:
        print("\nAll sources blocked. Using hardcoded fallback values.")
        print("These values are already embedded in the HTML file.")
        output = FALLBACK_DATA
    else:
        print(f"\nScrape successful. Merging with team metadata...")
        output = merge_scraped_with_fallback(scraped)

    with open(args.output, "w") as f:
        json.dump(output, f, indent=2)

    print(f"\nOutput written to: {args.output}")
    print(f"Teams: {len(output)}")
    print("\nTo update HTML:")
    print("  1. Open march_madness_2026.html")
    print("  2. Find: const TEAM_STATS = {")
    print("  3. Replace the entire constant with contents of " + args.output)
    print("  4. Wrap in: const TEAM_STATS = <json>;")


if __name__ == "__main__":
    main()

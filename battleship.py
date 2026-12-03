#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Морской бой (Battleship) — улучшенная версия
Игра 10×10 против компьютера с умной логикой добивания + прикольные фишки.
"""

import random
import os
import sys
import time
from datetime import datetime


# ========================== ЦВЕТА (ANSI) ==========================

class Colors:
    """ANSI-цвета для красивого вывода в терминале."""
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'

    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    GRAY = '\033[90m'

    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_BLUE = '\033[44m'
    BG_YELLOW = '\033[43m'


def colorize(text, color):
    """Оборачивает текст в цвет (если терминал поддерживает)."""
    if os.getenv('NO_COLOR') or not sys.stdout.isatty():
        return text
    return f"{color}{text}{Colors.RESET}"


# ========================== КОНСТАНТЫ ==========================

BOARD_SIZE = 10

# Состав флота: (длина, количество, название)
SHIP_CONFIG = [
    (4, 1, "Линкор"),
    (3, 2, "Крейсер"),
    (2, 3, "Эсминец"),
    (1, 4, "Катер"),
]

# Символы
EMPTY = '·'
SHIP = '■'
HIT = '✕'
MISS = '○'
SUNK = '※'

LETTERS = 'ABCDEFGHIJ'

# Сообщения при потоплении
SUNK_MESSAGES = {
    4: [
        "💥 ЛИНКОР УНИЧТОЖЕН! Это было эпично!",
        "🚢 Линкор отправился на дно. Море запомнит этот день.",
        "☠️ Четырёхпалубный красавец больше не в строю!",
    ],
    3: [
        "💥 Крейсер потоплен! Хорошая работа.",
        "🔥 Ещё один крейсер на дне морском!",
        "💣 Крейсер больше не угрожает.",
    ],
    2: [
        "💥 Эсминец уничтожен!",
        "⚡ Быстрый эсминец не успел уйти.",
        "☠️ Эсминец отправился к Нептуну.",
    ],
    1: [
        "💥 Катер потоплен. Маленький, но гордый!",
        "🚤 Один катер меньше.",
        "💣 Катер разнесён в щепки.",
    ],
}

# Подколки компьютера
COMPUTER_TAUNTS = [
    "Ха! Слабовато стреляешь...",
    "Я уже вижу твои корабли в бинокль 👀",
    "Море сегодня на моей стороне.",
    "Ты серьёзно думал, что я промахнусь?",
    "Готовься к сюрпризу...",
    "Мне нравится, как ты волнуешься.",
    "Это было слишком легко.",
    "Координаты угадал? Повезло...",
]

PLAYER_HIT_TAUNTS = [
    "Ой-ой-ой! Больно!",
    "Как ты вообще попал?!",
    "Ладно, засчитываю...",
    "Везучий день, да?",
    "Это было случайно, признайся.",
]


# ========================== КЛАСС КОРАБЛЯ ==========================

class Ship:
    """
    Класс, представляющий один корабль.
    """

    def __init__(self, positions, name="Корабль", length=1):
        """
        :param positions: список кортежей (row, col)
        :param name: название корабля
        :param length: длина
        """
        self.positions = set(positions)
        self.hits = set()
        self.name = name
        self.length = length

    def is_hit(self, row, col):
        return (row, col) in self.positions

    def register_hit(self, row, col):
        if (row, col) in self.positions:
            self.hits.add((row, col))
            return self.is_sunk()
        return False

    def is_sunk(self):
        return self.hits == self.positions

    def get_surrounding_cells(self):
        surround = set()
        for r, c in self.positions:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE:
                        if (nr, nc) not in self.positions:
                            surround.add((nr, nc))
        return surround


# ========================== КЛАСС ПОЛЯ ==========================

class Board:
    """Игровое поле 10×10."""

    def __init__(self, is_player=True):
        self.grid = [[EMPTY for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]
        self.ships = []
        self.shots = set()
        self.is_player = is_player
        self.shots_count = 0
        self.hits_count = 0

    def is_valid_position(self, row, col):
        return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE

    def can_place_ship(self, row, col, length, horizontal):
        positions = []
        for i in range(length):
            r = row if horizontal else row + i
            c = col + i if horizontal else col
            if not self.is_valid_position(r, c):
                return False
            positions.append((r, c))

        for r, c in positions:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    nr, nc = r + dr, c + dc
                    if self.is_valid_position(nr, nc) and self.grid[nr][nc] == SHIP:
                        return False
        return True

    def place_ship(self, row, col, length, horizontal, name="Корабль"):
        if not self.can_place_ship(row, col, length, horizontal):
            return False

        positions = []
        for i in range(length):
            r = row if horizontal else row + i
            c = col + i if horizontal else col
            self.grid[r][c] = SHIP
            positions.append((r, c))

        self.ships.append(Ship(positions, name, length))
        return True

    def place_ships_randomly(self):
        """Случайная расстановка всего флота."""
        for length, count, name in SHIP_CONFIG:
            for i in range(count):
                ship_name = f"{name}" if count == 1 else f"{name} {i+1}"
                placed = False
                attempts = 0
                while not placed and attempts < 2000:
                    horizontal = random.choice([True, False])
                    if horizontal:
                        row = random.randint(0, BOARD_SIZE - 1)
                        col = random.randint(0, BOARD_SIZE - length)
                    else:
                        row = random.randint(0, BOARD_SIZE - length)
                        col = random.randint(0, BOARD_SIZE - 1)
                    if self.place_ship(row, col, length, horizontal, ship_name):
                        placed = True
                    attempts += 1
                if not placed:
                    # Пересоздаём поле в крайне редком случае
                    self.__init__(self.is_player)
                    self.place_ships_randomly()
                    return

    def receive_shot(self, row, col):
        """
        Обрабатывает выстрел.
        :return: (result, sunk_ship or None)
                 result: 'hit' | 'miss' | 'already' | 'sunk'
        """
        if (row, col) in self.shots:
            return 'already', None

        self.shots.add((row, col))
        self.shots_count += 1

        if self.grid[row][col] == SHIP:
            self.grid[row][col] = HIT
            self.hits_count += 1
            for ship in self.ships:
                if ship.is_hit(row, col):
                    sunk = ship.register_hit(row, col)
                    if sunk:
                        for r, c in ship.positions:
                            self.grid[r][c] = SUNK
                        return 'sunk', ship
                    return 'hit', ship
        else:
            self.grid[row][col] = MISS
            return 'miss', None

        return 'miss', None

    def all_ships_sunk(self):
        return all(ship.is_sunk() for ship in self.ships)

    def remaining_ships(self):
        return sum(1 for ship in self.ships if not ship.is_sunk())

    def get_accuracy(self):
        if self.shots_count == 0:
            return 0.0
        return (self.hits_count / self.shots_count) * 100

    def get_display_grid(self, hide_ships=False):
        display = []
        for r in range(BOARD_SIZE):
            row = []
            for c in range(BOARD_SIZE):
                cell = self.grid[r][c]
                if hide_ships and cell == SHIP:
                    row.append(EMPTY)
                else:
                    row.append(cell)
            display.append(row)
        return display


# ========================== AI КОМПЬЮТЕРА ==========================

class ComputerAI:
    """
    AI с тремя уровнями сложности.
    """

    def __init__(self, difficulty='normal'):
        self.difficulty = difficulty  # easy / normal / hard
        self.mode = 'hunt'
        self.last_hits = []
        self.possible_targets = []
        self.tried = set()
        self.parity = True  # для hard-режима (шахматная раскраска)

    def reset(self):
        self.mode = 'hunt'
        self.last_hits = []
        self.possible_targets = []
        self.tried = set()

    def get_shot(self, player_board):
        # Сначала очередь целей
        while self.possible_targets:
            r, c = self.possible_targets.pop(0)
            if (r, c) not in self.tried and player_board.is_valid_position(r, c):
                self.tried.add((r, c))
                return r, c

        self.mode = 'hunt'
        self.last_hits = []

        # Hard: стреляем в шахматном порядке (эффективнее)
        if self.difficulty == 'hard':
            candidates = []
            for r in range(BOARD_SIZE):
                for c in range(BOARD_SIZE):
                    if (r + c) % 2 == 0 and (r, c) not in self.tried:
                        candidates.append((r, c))
            if candidates:
                choice = random.choice(candidates)
                self.tried.add(choice)
                return choice

        # Обычный случайный выстрел
        while True:
            r = random.randint(0, BOARD_SIZE - 1)
            c = random.randint(0, BOARD_SIZE - 1)
            if (r, c) not in self.tried:
                self.tried.add((r, c))
                return r, c

    def register_result(self, row, col, result, player_board):
        if result == 'miss':
            return

        if result in ('hit', 'sunk'):
            self.last_hits.append((row, col))
            self.mode = 'target'

            neighbors = [
                (row - 1, col), (row + 1, col),
                (row, col - 1), (row, col + 1)
            ]

            # В hard режиме приоритет направления
            if self.difficulty == 'hard' and len(self.last_hits) >= 2:
                # Определяем направление
                r1, c1 = self.last_hits[-2]
                r2, c2 = self.last_hits[-1]
                dr, dc = r2 - r1, c2 - c1
                # Добавляем клетки по направлению в начало очереди
                for mult in (1, -1):
                    nr, nc = row + dr * mult, col + dc * mult
                    if (player_board.is_valid_position(nr, nc) and
                            (nr, nc) not in self.tried):
                        self.possible_targets.insert(0, (nr, nc))

            for nr, nc in neighbors:
                if (player_board.is_valid_position(nr, nc) and
                        (nr, nc) not in self.tried and
                        (nr, nc) not in self.possible_targets):
                    self.possible_targets.append((nr, nc))

            if result == 'sunk':
                self.mode = 'hunt'
                self.last_hits = []
                # В hard режиме после потопления чистим очередь
                if self.difficulty == 'hard':
                    self.possible_targets = []


# ========================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========================

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')


def parse_coordinate(text):
    text = text.strip().upper().replace(' ', '')
    if not text:
        return None
    if text[0] not in LETTERS:
        return None
    row = LETTERS.index(text[0])
    try:
        col = int(text[1:]) - 1
    except ValueError:
        return None
    if not (0 <= col < BOARD_SIZE):
        return None
    return row, col


def colored_cell(cell):
    """Раскрашивает клетку."""
    if cell == SHIP:
        return colorize(cell, Colors.CYAN)
    elif cell == HIT:
        return colorize(cell, Colors.RED + Colors.BOLD)
    elif cell == SUNK:
        return colorize(cell, Colors.MAGENTA + Colors.BOLD)
    elif cell == MISS:
        return colorize(cell, Colors.GRAY)
    else:
        return colorize(cell, Colors.BLUE)


def print_boards(player_board, enemy_board, show_stats=True):
    """Красивый вывод двух полей."""
    print()
    title_left = colorize("  ВАШЕ ПОЛЕ  ", Colors.BG_BLUE + Colors.WHITE + Colors.BOLD)
    title_right = colorize(" ПОЛЕ ВРАГА ", Colors.BG_RED + Colors.WHITE + Colors.BOLD)
    print(f"  {title_left}                    {title_right}")

    header = "   " + " ".join(str(i + 1) for i in range(BOARD_SIZE))
    print(f" {header}      {header}")

    player_disp = player_board.get_display_grid(hide_ships=False)
    enemy_disp = enemy_board.get_display_grid(hide_ships=True)

    for i in range(BOARD_SIZE):
        p_cells = " ".join(colored_cell(c) for c in player_disp[i])
        e_cells = " ".join(colored_cell(c) for c in enemy_disp[i])
        letter = colorize(LETTERS[i], Colors.BOLD)
        print(f" {letter}  {p_cells}      {letter}  {e_cells}")

    print()
    legend = (f"  {colorize(SHIP, Colors.CYAN)} корабль  "
              f"{colorize(HIT, Colors.RED)} попадание  "
              f"{colorize(SUNK, Colors.MAGENTA)} потоплен  "
              f"{colorize(MISS, Colors.GRAY)} промах  "
              f"{colorize(EMPTY, Colors.BLUE)} пусто")
    print(legend)

    if show_stats:
        p_left = player_board.remaining_ships()
        e_left = enemy_board.remaining_ships()
        print(f"\n  🚢 Ваших кораблей: {colorize(str(p_left), Colors.GREEN)}   "
              f"Кораблей врага: {colorize(str(e_left), Colors.RED)}")
    print()


def print_banner():
    banner = f"""
{colorize('╔══════════════════════════════════════════════════════╗', Colors.CYAN)}
{colorize('║', Colors.CYAN)}          {colorize('⚓  МОРСКОЙ БОЙ  ⚓', Colors.BOLD + Colors.YELLOW)}                   {colorize('║', Colors.CYAN)}
{colorize('║', Colors.CYAN)}     Игрок против компьютера • 10×10 поле            {colorize('║', Colors.CYAN)}
{colorize('╚══════════════════════════════════════════════════════╝', Colors.CYAN)}
"""
    print(banner)


def place_player_ships(board):
    """Интерактивная расстановка + возможность авто-расстановки."""
    print(colorize("\n=== РАССТАНОВКА КОРАБЛЕЙ ===", Colors.BOLD + Colors.YELLOW))
    print("Формат: буква+число (A1, J10)")
    print("Ориентация: H — горизонтально, V — вертикально")
    print(f"Команды: {colorize('auto', Colors.GREEN)} — случайная расстановка, "
          f"{colorize('exit', Colors.RED)} — выход\n")

    choice = input("Расставить корабли автоматически? (y/n): ").strip().lower()
    if choice in ('y', 'д', 'yes', 'да', 'auto'):
        board.place_ships_randomly()
        print(colorize("✓ Корабли расставлены автоматически!", Colors.GREEN))
        print_boards(board, Board(is_player=False), show_stats=False)
        input("\nНажмите Enter, чтобы продолжить...")
        return

    for length, count, name in SHIP_CONFIG:
        for num in range(1, count + 1):
            placed = False
            ship_label = f"{name}" if count == 1 else f"{name} №{num}"
            while not placed:
                print_boards(board, Board(is_player=False), show_stats=False)
                print(colorize(f"Ставим: {ship_label} ({length} палубы)", Colors.YELLOW))

                coord_str = input("Координата носа (например B3) или 'auto'/'exit': ").strip()
                if coord_str.lower() in ('exit', 'quit', 'q'):
                    print("Выход из игры.")
                    sys.exit(0)
                if coord_str.lower() == 'auto':
                    # Добиваем оставшиеся корабли автоматически
                    remaining_config = []
                    # Упрощённо: просто пересоздаём всё
                    board.__init__(True)
                    board.place_ships_randomly()
                    print(colorize("✓ Оставшиеся корабли расставлены автоматически!", Colors.GREEN))
                    return

                pos = parse_coordinate(coord_str)
                if pos is None:
                    print(colorize("✗ Некорректные координаты! Пример: B5", Colors.RED))
                    continue

                orient_str = input("Ориентация (H/V): ").strip().upper()
                if orient_str not in ('H', 'V', 'Г', 'В'):
                    print(colorize("✗ Введите H или V", Colors.RED))
                    continue

                horizontal = orient_str in ('H', 'Г')
                row, col = pos

                full_name = f"{name}" if count == 1 else f"{name} {num}"
                if board.place_ship(row, col, length, horizontal, full_name):
                    print(colorize(f"✓ {full_name} установлен!", Colors.GREEN))
                    placed = True
                else:
                    print(colorize("✗ Нельзя поставить сюда (край / касание).", Colors.RED))


def show_radar(enemy_board):
    """
    Бонус «Радар»: открывает одну случайную неизвестную клетку с кораблём
    или просто случайную клетку.
    """
    candidates = []
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if (r, c) not in enemy_board.shots:
                candidates.append((r, c))

    if not candidates:
        print("Радар ничего нового не нашёл.")
        return

    # С вероятностью 70% пытаемся найти корабль
    ship_cells = [(r, c) for r, c in candidates if enemy_board.grid[r][c] == SHIP]
    if ship_cells and random.random() < 0.7:
        r, c = random.choice(ship_cells)
        print(colorize(f"🛰️  РАДАР: Обнаружена активность в районе {LETTERS[r]}{c+1}!", Colors.MAGENTA + Colors.BOLD))
    else:
        r, c = random.choice(candidates)
        print(colorize(f"🛰️  РАДАР: Просканирована клетка {LETTERS[r]}{c+1} — чисто.", Colors.CYAN))


def player_turn(player_board, enemy_board, radar_available):
    """
    Ход игрока.
    Возвращает (extra_turn: bool, radar_used: bool)
    """
    while True:
        print_boards(player_board, enemy_board)

        radar_hint = ""
        if radar_available:
            radar_hint = f" | {colorize('radar', Colors.MAGENTA)} — бонус радара"

        prompt = f"Ваш выстрел (A1–J10){radar_hint} или exit: "
        coord_str = input(prompt).strip()

        if coord_str.lower() in ('exit', 'quit', 'q'):
            print("Выход из игры.")
            sys.exit(0)

        if coord_str.lower() == 'radar' and radar_available:
            show_radar(enemy_board)
            return False, True  # ход не тратим, но радар использован

        if coord_str.lower() == 'radar' and not radar_available:
            print(colorize("Радар уже использован в этой игре!", Colors.YELLOW))
            continue

        pos = parse_coordinate(coord_str)
        if pos is None:
            print(colorize("✗ Некорректный ввод! Пример: C7", Colors.RED))
            continue

        row, col = pos
        result, ship = enemy_board.receive_shot(row, col)

        if result == 'already':
            print(colorize("✗ Вы уже стреляли сюда!", Colors.YELLOW))
            continue

        coord = f"{LETTERS[row]}{col+1}"

        if result == 'miss':
            print(colorize(f"💧 {coord} — Мимо!", Colors.BLUE))
            return False, False
        elif result == 'hit':
            print(colorize(f"🔥 {coord} — ПОПАДАНИЕ!", Colors.RED + Colors.BOLD))
            if random.random() < 0.4:
                print(colorize(f"   Компьютер: «{random.choice(PLAYER_HIT_TAUNTS)}»", Colors.DIM))
            return True, False
        elif result == 'sunk':
            msg = random.choice(SUNK_MESSAGES.get(ship.length, ["Корабль потоплен!"]))
            print(colorize(f"💥 {coord} — {msg}", Colors.MAGENTA + Colors.BOLD))
            print(colorize(f"   Уничтожен: {ship.name}", Colors.YELLOW))
            return True, False


def computer_turn(player_board, ai):
    """Ход компьютера. Возвращает True если получил доп. ход."""
    row, col = ai.get_shot(player_board)
    result, ship = player_board.receive_shot(row, col)

    coord = f"{LETTERS[row]}{col+1}"
    time.sleep(0.6)  # небольшая пауза для драматизма

    if result == 'miss':
        print(colorize(f"🤖 Компьютер → {coord} — Мимо.", Colors.GRAY))
        ai.register_result(row, col, 'miss', player_board)
        if random.random() < 0.25:
            print(colorize(f"   «{random.choice(COMPUTER_TAUNTS)}»", Colors.DIM))
        return False
    elif result == 'hit':
        print(colorize(f"🤖 Компьютер → {coord} — ПОПАДАНИЕ по вам!", Colors.RED))
        ai.register_result(row, col, 'hit', player_board)
        return True
    elif result == 'sunk':
        print(colorize(f"🤖 Компьютер → {coord} — потопил ваш {ship.name}!", Colors.MAGENTA + Colors.BOLD))
        ai.register_result(row, col, 'sunk', player_board)
        return True
    return False


def show_final_stats(player_board, enemy_board, winner, start_time, difficulty):
    """Красивая статистика в конце игры."""
    duration = datetime.now() - start_time
    minutes = int(duration.total_seconds() // 60)
    seconds = int(duration.total_seconds() % 60)

    print("\n" + colorize("═" * 50, Colors.CYAN))
    if winner == 'player':
        print(colorize("          🏆  ПОБЕДА!  🏆", Colors.GREEN + Colors.BOLD))
    else:
        print(colorize("          💀  ПОРАЖЕНИЕ  💀", Colors.RED + Colors.BOLD))
    print(colorize("═" * 50, Colors.CYAN))

    print(f"\n  Сложность:     {difficulty.upper()}")
    print(f"  Время игры:    {minutes} мин {seconds} сек")
    print(f"  Ваши выстрелы: {enemy_board.shots_count}  "
          f"(точность {enemy_board.get_accuracy():.1f}%)")
    print(f"  Выстрелы ИИ:   {player_board.shots_count}  "
          f"(точность {player_board.get_accuracy():.1f}%)")
    print(f"  Осталось ваших кораблей: {player_board.remaining_ships()}")
    print()


def choose_difficulty():
    """Выбор сложности."""
    print(colorize("\nВыберите сложность:", Colors.BOLD))
    print(f"  1. {colorize('Easy', Colors.GREEN)}   — компьютер стреляет почти случайно")
    print(f"  2. {colorize('Normal', Colors.YELLOW)} — стандартный умный AI (по умолчанию)")
    print(f"  3. {colorize('Hard', Colors.RED)}   — шахматная стратегия + умное добивание")

    while True:
        choice = input("\nВаш выбор (1/2/3): ").strip()
        if choice in ('1', 'easy', 'e', 'лёгкий'):
            return 'easy'
        elif choice in ('2', 'normal', 'n', '', 'обычный'):
            return 'normal'
        elif choice in ('3', 'hard', 'h', 'сложный'):
            return 'hard'
        print("Введите 1, 2 или 3")


# ========================== ГЛАВНАЯ ФУНКЦИЯ ==========================

def main():
    clear_screen()
    print_banner()

    difficulty = choose_difficulty()
    print(colorize(f"\n✓ Выбрана сложность: {difficulty.upper()}", Colors.GREEN))

    player_board = Board(is_player=True)
    enemy_board = Board(is_player=False)

    place_player_ships(player_board)

    print(colorize("\nКомпьютер расставляет корабли...", Colors.CYAN))
    time.sleep(0.8)
    enemy_board.place_ships_randomly()
    print(colorize("✓ Готово! Бой начинается!\n", Colors.GREEN))
    time.sleep(0.5)

    ai = ComputerAI(difficulty=difficulty)
    radar_available = True
    player_turn_active = True
    start_time = datetime.now()

    print(colorize("💡 Подсказка: один раз за игру можно ввести команду 'radar'", Colors.DIM))

    while True:
        if player_turn_active:
            extra = True
            while extra:
                if enemy_board.all_ships_sunk():
                    print_boards(player_board, enemy_board)
                    show_final_stats(player_board, enemy_board, 'player', start_time, difficulty)
                    return
                extra, radar_used = player_turn(player_board, enemy_board, radar_available)
                if radar_used:
                    radar_available = False
            player_turn_active = False
        else:
            extra = True
            while extra:
                if player_board.all_ships_sunk():
                    print_boards(player_board, enemy_board)
                    show_final_stats(player_board, enemy_board, 'computer', start_time, difficulty)
                    return
                extra = computer_turn(player_board, ai)
                time.sleep(0.4)
            player_turn_active = True


def play_loop():
    """Цикл игр с возможностью сыграть ещё раз."""
    while True:
        try:
            main()
        except KeyboardInterrupt:
            print(colorize("\n\nИгра прервана. До встречи в море! ⚓", Colors.CYAN))
            sys.exit(0)

        again = input(colorize("\nСыграть ещё раз? (y/n): ", Colors.YELLOW)).strip().lower()
        if again not in ('y', 'д', 'yes', 'да'):
            print(colorize("\nСпасибо за игру! ⚓", Colors.CYAN))
            break
        clear_screen()


if __name__ == "__main__":
    play_loop()

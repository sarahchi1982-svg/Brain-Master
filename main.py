import json
import random
import time
from pathlib import Path

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.core.window import Window

# Brain Master - Android/Kivy edition
# Scores are stored in Kivy's private app data folder.

Window.clearcolor = (0.035, 0.045, 0.14, 1)

LEVELS = {
    "Easy":   {"maximum": 20, "attempts": 8, "points": 10},
    "Medium": {"maximum": 50, "attempts": 7, "points": 20},
    "Hard":   {"maximum": 100, "attempts": 6, "points": 30},
}

BG = (0.035, 0.045, 0.14, 1)
PANEL = (0.085, 0.10, 0.25, 1)
PURPLE = (0.38, 0.20, 0.85, 1)
BLUE = (0.08, 0.48, 0.90, 1)
GOLD = (1.0, 0.68, 0.08, 1)
WHITE = (0.96, 0.97, 1, 1)
MUTED = (0.72, 0.76, 0.88, 1)
GREEN = (0.12, 0.68, 0.42, 1)
RED = (0.82, 0.20, 0.28, 1)


def make_label(text, size=18, color=WHITE, height=None, bold=False):
    w = Label(
        text=text, font_size=dp(size), color=color,
        halign="center", valign="middle", bold=bold,
        size_hint_y=None if height else 1,
        height=dp(height) if height else None
    )
    w.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0] - dp(12), None)))
    return w


class BrainButton(Button):
    def __init__(self, bg=PURPLE, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = bg
        self.color = WHITE
        self.font_size = dp(17)
        self.bold = True
        self.size_hint_y = None
        self.height = dp(52)


class BrainMasterApp(App):
    def build(self):
        self.title = "Brain Master"
        self.player_name = "Player"
        self.scores = []
        self.level_name = "Easy"
        self.secret = 1
        self.attempts_left = 0
        self.hints_used = 0
        self.started_at = 0
        self.round_active = False

        self.score_path = Path(self.user_data_dir) / "brain_master_scores.json"
        self.load_scores()

        self.manager = ScreenManager(transition=FadeTransition())
        for name, screen_cls in [
            ("welcome", WelcomeScreen),
            ("menu", MenuScreen),
            ("levels", LevelsScreen),
            ("game", GameScreen),
            ("leaderboard", LeaderboardScreen),
            ("stats", StatsScreen),
            ("howto", HowToScreen),
        ]:
            self.manager.add_widget(screen_cls(name=name, app=self))
        self.manager.current = "welcome"
        return self.manager

    def load_scores(self):
        try:
            self.scores = json.loads(self.score_path.read_text(encoding="utf-8"))
            if not isinstance(self.scores, list):
                self.scores = []
        except (OSError, ValueError, TypeError):
            self.scores = []

    def save_scores(self):
        self.score_path.parent.mkdir(parents=True, exist_ok=True)
        self.score_path.write_text(
            json.dumps(self.scores, indent=2), encoding="utf-8"
        )

    def add_score(self, score, elapsed):
        self.scores.append({
            "name": self.player_name,
            "score": int(score),
            "difficulty": self.level_name,
            "time": round(elapsed, 2),
        })
        self.save_scores()

    def start_round(self, level_name):
        self.level_name = level_name
        level = LEVELS[level_name]
        self.secret = random.randint(1, level["maximum"])
        self.attempts_left = level["attempts"]
        self.hints_used = 0
        self.started_at = time.time()
        self.round_active = True
        self.manager.get_screen("game").refresh_round()
        self.manager.current = "game"

    def show_message(self, title, message):
        content = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(12))
        content.add_widget(make_label(message, size=17))
        close = BrainButton(text="OK", bg=PURPLE)
        content.add_widget(close)
        popup = Popup(title=title, content=content, size_hint=(0.86, 0.42))
        close.bind(on_release=popup.dismiss)
        popup.open()


class BaseScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.root_box = BoxLayout(
            orientation="vertical", padding=[dp(20), dp(22)],
            spacing=dp(12)
        )
        self.add_widget(self.root_box)

    def heading(self, subtitle=None):
        self.root_box.add_widget(make_label("🧠 BRAIN MASTER", 27, GOLD, 52, True))
        if subtitle:
            self.root_box.add_widget(make_label(subtitle, 16, MUTED, 42))


class WelcomeScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.heading("Train your brain. Beat the challenge.")
        self.root_box.add_widget(make_label("Enter your player name", 17, WHITE, 40))
        self.name_input = TextInput(
            hint_text="Your name", multiline=False, size_hint_y=None,
            height=dp(50), font_size=dp(18), padding=[dp(12), dp(12)]
        )
        self.root_box.add_widget(self.name_input)
        self.root_box.add_widget(BrainButton(text="LET'S PLAY", bg=GREEN, on_release=self.enter_game))
        self.root_box.add_widget(make_label("Guess the hidden number and earn points!", 14, MUTED))

    def enter_game(self, *_):
        name = self.name_input.text.strip()
        self.app.player_name = name[:20] if name else "Player"
        self.app.manager.current = "menu"


class MenuScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.heading("Welcome to the challenge!")
        self.root_box.add_widget(make_label("Choose what you want to do", 17, MUTED, 40))
        for title, target, color in [
            ("▶  PLAY GAME", "levels", GREEN),
            ("🏆  HIGH SCORES", "leaderboard", PURPLE),
            ("📊  STATISTICS", "stats", BLUE),
            ("❔  HOW TO PLAY", "howto", (0.55, 0.30, 0.70, 1)),
        ]:
            btn = BrainButton(text=title, bg=color)
            btn.bind(on_release=lambda _btn, t=target: self.go(t))
            self.root_box.add_widget(btn)
        self.root_box.add_widget(BrainButton(text="CHANGE PLAYER", bg=(0.25, 0.28, 0.42, 1), on_release=lambda *_: setattr(self.app.manager, "current", "welcome")))

    def go(self, target):
        self.app.manager.get_screen(target).refresh()
        self.app.manager.current = target


class LevelsScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.heading("Choose your difficulty")
        self.root_box.add_widget(make_label("Higher difficulty means more points!", 15, MUTED, 42))
        for name, color in [("Easy", GREEN), ("Medium", BLUE), ("Hard", RED)]:
            info = LEVELS[name]
            btn = BrainButton(
                text=f"{name.upper()}   •   1–{info['maximum']}   •   {info['attempts']} tries",
                bg=color
            )
            btn.bind(on_release=lambda _btn, n=name: self.app.start_round(n))
            self.root_box.add_widget(btn)
        self.root_box.add_widget(BrainButton(text="BACK TO MENU", bg=(0.25, 0.28, 0.42, 1), on_release=lambda *_: setattr(self.app.manager, "current", "menu")))


class GameScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.heading("Find the secret number!")
        self.range_label = make_label("", 16, MUTED, 34)
        self.root_box.add_widget(self.range_label)
        self.attempt_label = make_label("", 18, GOLD, 38, True)
        self.root_box.add_widget(self.attempt_label)
        self.guess_input = TextInput(
            hint_text="Enter a number", multiline=False, input_filter="int",
            size_hint_y=None, height=dp(54), font_size=dp(22),
            halign="center", padding=[dp(10), dp(10)]
        )
        self.root_box.add_widget(self.guess_input)
        self.root_box.add_widget(BrainButton(text="SUBMIT GUESS", bg=GREEN, on_release=self.submit_guess))
        self.root_box.add_widget(BrainButton(text="GET A HINT", bg=BLUE, on_release=self.give_hint))
        self.feedback = make_label("Good luck!", 16, WHITE)
        self.root_box.add_widget(self.feedback)
        self.result_actions = BoxLayout(
            orientation="vertical", spacing=dp(7),
            size_hint_y=None, height=0
        )
        self.root_box.add_widget(self.result_actions)
        self.root_box.add_widget(BrainButton(text="QUIT ROUND", bg=(0.35, 0.20, 0.32, 1), on_release=self.quit_round))

    def refresh_round(self):
        level = LEVELS[self.app.level_name]
        self.range_label.text = f"{self.app.level_name} • Guess from 1 to {level['maximum']}"
        self.guess_input.text = ""
        self.attempt_label.text = f"Attempts left: {self.app.attempts_left}"
        self.feedback.text = "A hint costs 20 possible bonus points."
        self.guess_input.disabled = False
        self.result_actions.clear_widgets()
        self.result_actions.height = 0

    def give_hint(self, *_):
        if not self.app.round_active:
            return
        self.app.hints_used += 1
        level = LEVELS[self.app.level_name]
        parity = "EVEN" if self.app.secret % 2 == 0 else "ODD"
        half = "upper" if self.app.secret > level["maximum"] // 2 else "lower"
        self.feedback.text = f"Hint: The number is {parity} and in the {half} half."

    def submit_guess(self, *_):
        if not self.app.round_active:
            return
        raw = self.guess_input.text.strip()
        if not raw:
            self.feedback.text = "Enter a number first."
            return
        guess = int(raw)
        maximum = LEVELS[self.app.level_name]["maximum"]
        if not 1 <= guess <= maximum:
            self.feedback.text = f"Choose a number from 1 to {maximum}."
            return

        if guess == self.app.secret:
            elapsed = time.time() - self.app.started_at
            points = LEVELS[self.app.level_name]["points"] * self.app.attempts_left + max(0, 100 - self.app.hints_used * 20)
            self.app.add_score(points, elapsed)
            self.app.round_active = False
            self.guess_input.disabled = True
            self.attempt_label.text = "CHALLENGE COMPLETE!"
            self.feedback.text = f"Correct! The number was {self.app.secret}.\nScore: {points} points • Time: {elapsed:.1f}s"
            self.root_box.add_widget(BrainButton(text="PLAY AGAIN", bg=GREEN, on_release=lambda *_: setattr(self.app.manager, "current", "levels")))
            self.root_box.add_widget(BrainButton(text="MAIN MENU", bg=PURPLE, on_release=lambda *_: setattr(self.app.manager, "current", "menu")))
            return

        self.app.attempts_left -= 1
        self.attempt_label.text = f"Attempts left: {self.app.attempts_left}"
        self.feedback.text = "Too low! Try higher." if guess < self.app.secret else "Too high! Try lower."
        self.guess_input.text = ""

        if self.app.attempts_left <= 0:
            self.app.round_active = False
            self.guess_input.disabled = True
            self.feedback.text += f"\nGame over. The number was {self.app.secret}."
            self.root_box.add_widget(BrainButton(text="TRY AGAIN", bg=GREEN, on_release=lambda *_: setattr(self.app.manager, "current", "levels")))
            self.root_box.add_widget(BrainButton(text="MAIN MENU", bg=PURPLE, on_release=lambda *_: setattr(self.app.manager, "current", "menu")))

    def quit_round(self, *_):
        self.app.round_active = False
        self.app.manager.current = "menu"


class LeaderboardScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.heading("Top 10 players")
        self.body = BoxLayout(orientation="vertical", spacing=dp(6))
        self.root_box.add_widget(self.body)
        self.root_box.add_widget(BrainButton(text="BACK TO MENU", bg=PURPLE, on_release=lambda *_: setattr(self.app.manager, "current", "menu")))

    def refresh(self):
        self.body.clear_widgets()
        scores = sorted(self.app.scores, key=lambda item: item.get("score", 0), reverse=True)[:10]
        if not scores:
            self.body.add_widget(make_label("No scores yet. Be the first!", 16, MUTED))
            return
        scroll = ScrollView()
        rows = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5))
        rows.bind(minimum_height=rows.setter("height"))
        for i, item in enumerate(scores, 1):
            rows.add_widget(make_label(
                f"{i}. {item.get('name','Player')}  —  {item.get('score',0)} pts  ({item.get('difficulty','')})",
                15, WHITE, 42
            ))
        scroll.add_widget(rows)
        self.body.add_widget(scroll)


class StatsScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.heading("Your game statistics")
        self.body = BoxLayout(orientation="vertical", spacing=dp(8))
        self.root_box.add_widget(self.body)
        self.root_box.add_widget(BrainButton(text="BACK TO MENU", bg=PURPLE, on_release=lambda *_: setattr(self.app.manager, "current", "menu")))

    def refresh(self):
        self.body.clear_widgets()
        scores = self.app.scores
        if not scores:
            self.body.add_widget(make_label("No games played yet.", 17, MUTED))
            return
        best = max(scores, key=lambda item: item.get("score", 0))
        average = sum(item.get("score", 0) for item in scores) / len(scores)
        for line in [
            f"Total completed games: {len(scores)}",
            f"Highest score: {best.get('score', 0)}",
            f"Best player: {best.get('name', 'Player')}",
            f"Average score: {average:.2f}",
        ]:
            self.body.add_widget(make_label(line, 17, WHITE, 48))


class HowToScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.heading("How to play")
        instructions = (
            "1. Choose Easy, Medium or Hard.\n\n"
            "2. Guess the hidden number in the range shown.\n\n"
            "3. You have a limited number of attempts.\n\n"
            "4. Use GET A HINT for an even/odd and upper/lower clue.\n\n"
            "5. Correct guesses earn points. Fewer hints help you score more.\n\n"
            "6. Check the leaderboard and statistics."
        )
        self.root_box.add_widget(make_label(instructions, 16, WHITE))
        self.root_box.add_widget(BrainButton(text="BACK TO MENU", bg=PURPLE, on_release=lambda *_: setattr(self.app.manager, "current", "menu")))


if __name__ == "__main__":
    BrainMasterApp().run()

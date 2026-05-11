import random
import customtkinter as ctk
from tkinter import messagebox
import time
import threading
import string
import requests
import json
import os

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

LEADERBOARD_FILE = "leaderboard.json"

# ---------------- RANDOM WORD + HINT ----------------
def get_random_word():
    try:
        res = requests.get("https://random-word-api.herokuapp.com/word?number=1", timeout=5)
        word = res.json()[0]

        dict_res = requests.get(f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}", timeout=5)
        data = dict_res.json()

        if isinstance(data, list) and "meanings" in data[0]:
            meaning = data[0]["meanings"][0]["definitions"][0]["definition"]
            category = data[0]["meanings"][0].get("partOfSpeech", "General")
            hint = f"Meaning: {meaning[:60]}..."
        else:
            hint = f"Starts with '{word[0].upper()}' and has {len(word)} letters"
            category = "General"

        return word.lower(), hint, category.capitalize()

    except:
        return "python", "A programming language", "Technology"


class HangmanGame:
    def __init__(self, root):
        self.root = root
        self.root.title("🔥 Ultimate Hangman Game")
        self.root.geometry("900x650")

        self.score = 0
        self.running = False

        self.show_difficulty_screen()

    # ---------------- LEADERBOARD ----------------
    def save_score(self):
        name = self.player_name.get() if hasattr(self, "player_name") else "Player"

        data = []
        if os.path.exists(LEADERBOARD_FILE):
            with open(LEADERBOARD_FILE, "r") as f:
                data = json.load(f)

        data.append({"name": name, "score": self.score})
        data = sorted(data, key=lambda x: x["score"], reverse=True)[:10]

        with open(LEADERBOARD_FILE, "w") as f:
            json.dump(data, f, indent=4)

    def show_leaderboard(self):
        self.clear_screen()

        frame = ctk.CTkFrame(self.root)
        frame.pack(expand=True, padx=40, pady=40)

        ctk.CTkLabel(frame, text="🏆 Leaderboard", font=("Arial", 26, "bold")).pack(pady=20)

        if os.path.exists(LEADERBOARD_FILE):
            with open(LEADERBOARD_FILE, "r") as f:
                data = json.load(f)

            for i, entry in enumerate(data):
                ctk.CTkLabel(frame, text=f"{i+1}. {entry['name']} - {entry['score']}").pack()
        else:
            ctk.CTkLabel(frame, text="No scores yet").pack()

        ctk.CTkButton(frame, text="Back", command=self.show_difficulty_screen).pack(pady=20)

    # ---------------- DIFFICULTY ----------------
    def show_difficulty_screen(self):
        self.clear_screen()

        frame = ctk.CTkFrame(self.root)
        frame.pack(expand=True, padx=40, pady=40)

        ctk.CTkLabel(frame, text="🎮 Ultimate Hangman", font=("Arial", 28, "bold")).pack(pady=10)

        self.player_name = ctk.CTkEntry(frame, placeholder_text="Enter your name")
        self.player_name.pack(pady=10)

        ctk.CTkButton(frame, text="Easy", command=lambda: self.start_game(8, 90)).pack(pady=5)
        ctk.CTkButton(frame, text="Medium", command=lambda: self.start_game(6, 60)).pack(pady=5)
        ctk.CTkButton(frame, text="Hard", command=lambda: self.start_game(4, 40)).pack(pady=5)

        ctk.CTkButton(frame, text="🏆 Leaderboard", command=self.show_leaderboard).pack(pady=10)

    # ---------------- START ----------------
    def start_game(self, attempts, timer):
        self.attempts = attempts
        self.timer_seconds = timer
        self.running = True

        self.word, self.hint, self.category = get_random_word()

        self.display = ["_"] * len(self.word)
        self.guessed = []

        self.create_ui()
        self.start_timer()

    # ---------------- UI ----------------
    def create_ui(self):
        self.clear_screen()

        main = ctk.CTkFrame(self.root)
        main.pack(expand=True, fill="both", padx=20, pady=20)

        ctk.CTkLabel(main, text="🔥 Hangman", font=("Arial", 26, "bold")).pack(pady=10)

        self.word_label = ctk.CTkLabel(main, text=" ".join(self.display), font=("Consolas", 32, "bold"))
        self.word_label.pack(pady=15)

        # ✅ RESTORED CATEGORY
        self.category_label = ctk.CTkLabel(main, text=f"📂 Category: {self.category}", font=("Arial", 14))
        self.category_label.pack()

        self.timer_label = ctk.CTkLabel(main, text=f"⏱ {self.timer_seconds}s")
        self.timer_label.pack()

        self.entry = ctk.CTkEntry(main, placeholder_text="Enter letter")
        self.entry.pack(pady=10)

        ctk.CTkButton(main, text="Guess", command=self.check_guess).pack()
        ctk.CTkButton(main, text="Hint", command=self.show_hint).pack()

        # Keyboard
        self.keyboard_frame = ctk.CTkFrame(main)
        self.keyboard_frame.pack(pady=10)

        for i, l in enumerate(string.ascii_lowercase):
            ctk.CTkButton(self.keyboard_frame, text=l, width=30,
                          command=lambda x=l: self.keyboard_input(x)).grid(row=i//9, column=i%9)

        self.status = ctk.CTkLabel(main, text=f"❤️ {self.attempts}   💰 {self.score}")
        self.status.pack(pady=10)

    # ---------------- TIMER ----------------
    def start_timer(self):
        def countdown():
            while self.timer_seconds > 0 and self.running:
                time.sleep(1)
                if not self.running:
                    return
                self.timer_seconds -= 1
                self.timer_label.configure(text=f"⏱ {self.timer_seconds}s")

            if self.running:
                self.game_over()

        threading.Thread(target=countdown, daemon=True).start()

    # ---------------- INPUT ----------------
    def keyboard_input(self, letter):
        self.entry.delete(0, "end")
        self.entry.insert(0, letter)
        self.check_guess()

    def check_guess(self):
        if not self.running:
            return

        guess = self.entry.get().lower()
        self.entry.delete(0, "end")

        if len(guess) != 1 or not guess.isalpha() or guess in self.guessed:
            return

        self.guessed.append(guess)

        if guess in self.word:
            for i in range(len(self.word)):
                if self.word[i] == guess:
                    self.display[i] = guess
        else:
            self.attempts -= 1

        self.update_ui()

        if "_" not in self.display:
            self.running = False
            self.display = list(self.word)
            self.word_label.configure(text=" ".join(self.display))
            self.status.configure(text=f"🎉 You Won! Word: {self.word}")
            messagebox.showinfo("Win", f"You guessed it! {self.word}")
            self.save_score()
            self.root.after(2000, self.reset_game)

        if self.attempts == 0:
            self.game_over()

    # ---------------- GAME OVER ----------------
    def game_over(self):
        if not self.running:
            return

        self.running = False
        self.display = list(self.word)
        self.word_label.configure(text=" ".join(self.display))

        self.status.configure(text=f"💀 Time's Up! Word: {self.word}")

        self.entry.configure(state="disabled")
        for w in self.keyboard_frame.winfo_children():
            w.configure(state="disabled")

        messagebox.showerror("Game Over", f"The correct word was: {self.word}")
        self.save_score()
        self.root.after(3000, self.reset_game)

    def update_ui(self):
        self.word_label.configure(text=" ".join(self.display))
        self.status.configure(text=f"❤️ {self.attempts}   💰 {self.score}")

    def show_hint(self):
        messagebox.showinfo("💡 Hint", self.hint)

    def reset_game(self):
        self.running = False
        self.show_difficulty_screen()

    def clear_screen(self):
        for w in self.root.winfo_children():
            w.destroy()


if __name__ == "__main__":
    root = ctk.CTk()
    app = HangmanGame(root)
    root.mainloop()
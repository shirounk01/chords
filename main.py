import sys
from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QPushButton,
    QHBoxLayout,
    QLabel,
)
from PyQt6.QtCore import QTimer, QUrl, Qt
from PyQt6.QtWebEngineWidgets import QWebEngineView

import random
import re
from datetime import datetime
import rtmidi
import time
from rtmidi.midiconstants import NOTE_ON, NOTE_OFF
import requests
from bs4 import BeautifulSoup

TIME = 300
BASE_WEBSITE = "https://www.pianochord.org/{}.html"
CHORDS = [
    "{}-major",
    "{}m{}",
    "{}7{}",
    "{}m7{}",
    "{}maj7{}",
    "{}minmaj7{}",
    "{}6{}",
    "{}m6{}",
    "{}6-9",
    "{}5",
    "{}-extended",
    "{}m9{}",
    "{}maj9{}",
    "{}11",
    "{}m11{}",
    "{}maj11{}",
    "{}13",
    "{}m13{}",
    "{}maj13{}",
    "{}-add",
    "{}7-5",
    "{}-altered",
    "{}-sus",
    "{}-dim",
    "{}-dim7",
    "{}m7b5",
    "{}-aug",
    "{}-aug7",
]
NOTES = [
    "C",
    ["C", "sharp"],
    ["D", "flat"],
    "D",
    ["D", "sharp"],
    ["E", "flat"],
    "E",
    "F",
    ["F", "sharp"],
    ["G", "flat"],
    "G",
    ["G", "sharp"],
    ["A", "flat"],
    "A",
    ["A", "sharp"],
    ["B", "flat"],
    "B",
]
NOTES_MAP = {
    "C": 0,
    "C#": 1,
    "Db": 1,
    "D": 2,
    "D#": 3,
    "Eb": 3,
    "E": 4,
    "F": 5,
    "F#": 6,
    "Gb": 6,
    "G": 7,
    "G#": 8,
    "Ab": 8,
    "A": 9,
    "A#": 10,
    "Bb": 10,
    "B": 11,
}

ZOOM_MULTIPLIERS = [1, 1.1, 1.25]


class WebBrowser(QWidget):

    DEFAULT_SIZE = (1000, 750)

    def __init__(self):
        super().__init__()
        self.left_time = TIME
        self.total_time = 0
        self.timer_flag = False
        self.zoom_counter = 0

        self.midi_out = rtmidi.MidiOut()
        self.midi_out.open_port(0)
        self.midi_out.is_port_open()

        self.setWindowTitle("Piano chord timed practice")
        self.setFixedSize(*WebBrowser.DEFAULT_SIZE)

        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        self.web_view = QWebEngineView()
        self.next_chord()

        self.add_minute_button = QPushButton("+1min")
        self.add_minute_button.clicked.connect(self.add_minute)
        self.add_minute_button.setFixedWidth(100)

        self.sound_button = QPushButton("🔊")
        self.sound_button.clicked.connect(self.play_chord)
        self.sound_button.setFixedWidth(100)

        self.stop_timer_button = QPushButton("⏯")
        self.stop_timer_button.clicked.connect(self.switch_timer_flag)
        self.stop_timer_button.setFixedWidth(100)

        self.next_chord_button = QPushButton("Next chord")
        self.next_chord_button.clicked.connect(self.next_chord)
        self.next_chord_button.setFixedWidth(100)

        self.countdown_label = QLabel(self)
        self.countdown_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.countdown_label.setStyleSheet(
            "font-size: 25px; font-family: Courier; font-weight: 900"
        )

        self.countdown = QTimer()
        self.countdown.timeout.connect(self.update_time)
        self.countdown.start(1000)

        nav_layout = QHBoxLayout()
        nav_layout.addWidget(self.add_minute_button)
        nav_layout.addWidget(self.stop_timer_button)
        nav_layout.addWidget(self.countdown_label)
        nav_layout.addWidget(self.sound_button)
        nav_layout.addWidget(self.next_chord_button)

        self.total_time_label = QLabel(self)
        self.total_time_label.setFixedHeight(20)
        self.total_time_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.total_time_label.setStyleSheet(
            "font-size: 15px; font-family: Courier; font-weight: 900; color: gray"
        )

        self.zoom_button = QPushButton("👁")
        self.zoom_button.setFixedWidth(25)
        self.zoom_button.clicked.connect(self.zoom_window)

        bottom_layout = QHBoxLayout()
        bottom_layout.addWidget(self.zoom_button)
        bottom_layout.addWidget(self.total_time_label)

        self.layout.addLayout(nav_layout)
        self.layout.addWidget(self.web_view)
        self.layout.addLayout(bottom_layout)

    def switch_timer_flag(self):
        self.timer_flag = not self.timer_flag
        change_button_color = (
            "background-color : lightskyblue" if self.timer_flag else ""
        )
        self.stop_timer_button.setStyleSheet(change_button_color)

    def zoom_window(self):
        self.zoom_counter = (self.zoom_counter + 1) % len(ZOOM_MULTIPLIERS)
        self.setFixedSize(
            *tuple(
                int(size * ZOOM_MULTIPLIERS[self.zoom_counter])
                for size in WebBrowser.DEFAULT_SIZE
            )
        )
        self.web_view.setZoomFactor(ZOOM_MULTIPLIERS[self.zoom_counter])

        frame_geometry = self.frameGeometry()
        screen_center = QApplication.primaryScreen().availableGeometry().center()
        frame_geometry.moveCenter(screen_center)
        self.move(frame_geometry.topLeft())

    def add_minute(self):
        self.left_time += 60
        self.update_time_label()

    def next_chord(self):
        self.left_time = TIME
        self.link = self.fetch_link()
        self.web_view.setUrl(self.link)
        self.web_view.loadFinished.connect(self.on_page_loaded)

    def on_page_loaded(self):
        js = """
        // accept the cookies
        document.querySelector('button[aria-label=\"Consent\"]')?.click(); 

        // hides the scrolling bar
        document.body.style.overflow = 'hidden';
        document.documentElement.style.overflow = 'hidden';

        // disables all actions
        var blocker = document.createElement('div');
        blocker.style.position = 'fixed';
        blocker.style.top = '0';
        blocker.style.left = '0';
        blocker.style.width = '100vw';
        blocker.style.height = '100vh';
        blocker.style.zIndex = '999999';
        blocker.style.pointerEvents = 'all';
        blocker.style.background = 'transparent';
        document.body.appendChild(blocker);
        """
        self.web_view.page().runJavaScript(js)

    def fetch_link(self):
        random_chord = random.choice(CHORDS)
        random_note = random.choice(NOTES)
        print(random_chord, random_note)
        if random_chord.count("{}") == 2:
            if len(random_note) == 2:
                page = random_chord.format(random_note[0], "-" + random_note[1])
            else:
                page = random_chord.format(random_note, "")
        else:
            if len(random_note) == 2:
                page = random_chord.format(random_note[0] + "-" + random_note[1] + "-")
            else:
                page = random_chord.format(random_note)
        print(BASE_WEBSITE.format(page.lower()))
        return QUrl(BASE_WEBSITE.format(re.sub(r"-+", "-", page.lower())))

    def update_time(self):
        if not self.timer_flag:
            if self.left_time:
                self.left_time -= 1
                self.total_time += 1
            else:
                self.next_chord()
            self.update_time_label()
            self.update_total_time_label()

    def update_time_label(self):
        time_string_format = "{:02d}:{:02d}"
        self.countdown_label.setText(
            time_string_format.format(self.left_time // 60, self.left_time % 60)
        )

    def update_total_time_label(self):
        total_time_string_format = "You've practiced for {:02d}:{:02d}"
        self.total_time_label.setText(
            total_time_string_format.format(self.total_time // 60, self.total_time % 60)
        )

    def play_chord(self):
        response = requests.get(self.link.toString())
        soup = BeautifulSoup(response.text, "html.parser")
        notes = (
            [span.text for span in soup.find_all("span", class_="notes")][0]
            .replace("Notes:", "")
            .split("/")[0]
            .replace(" ", "")
            .split("-")
        )

        notes_pitch = [list(NOTES_MAP).index(note) for note in notes]
        notes_octave = [0]
        for index in range(1, len(notes_pitch)):
            value = 1 if notes_pitch[index] < notes_pitch[index - 1] else 0
            notes_octave += [notes_octave[index - 1] + value]
        self.play_chord_sound(notes, notes_octave)
        self.play_chord_sound(notes, notes_octave, delay=0)

    def play_chord_sound(self, notes, notes_octave, delay=1):
        for note, octave in zip(notes, notes_octave):
            self.midi_out.send_message(
                [NOTE_ON, NOTES_MAP[note] + 60 + 12 * octave, 100]
            )
            time.sleep(delay)
        time.sleep(0.5)
        for note, octave in zip(notes, notes_octave):
            self.midi_out.send_message(
                [NOTE_OFF, NOTES_MAP[note] + 60 + 12 * octave, 100]
            )
        time.sleep(0.5)


if __name__ == "__main__":

    app = QApplication(sys.argv)
    browser = WebBrowser()
    browser.show()
    app.exec()
    if browser.total_time >= 60:
        with open("log.txt", "a") as file:
            log_string = "[{}] practiced for {:02d}:{:02d}".format(
                datetime.today().strftime("%d-%m-%Y %H:%M:%S"),
                browser.total_time // 60,
                browser.total_time % 60,
            )
            file.write(log_string + "\n")

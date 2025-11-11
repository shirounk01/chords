# Piano Chords Practice App

Use this app in order to practice various piano chords. This app randomly picks a chord from [pianochords.org](https://www.pianochord.org/) and displays it, allowing the user to practice for a set amount of time (default at 5 minutes each).

The app has the following features:
- _Timer (per chord)_: allows the user to play the chord for a set amount of time
- _Timer (per session)_: allows the user to see how much time they have spent practicing, this is saved in a file for further reference
- _Pause button_: it pauses both timers allowing the user to take a breather
- _+1 min button_: it adds a minute to the chord timer
- _Zoom button_: it increases the size of the windows
- _Play chord button_: it generates the sound of the chord each tile at a time and then all played at once
- _Next chord button_: it allows the user to skip the current chord

## How to run the app

1. Create a virtual environment for the app


```bash
python -m venv venv_name
venv_name\Scripts\activate
```

2. Install the required packages

```bash
pip install -r requirements.txt
```

3. Run the application
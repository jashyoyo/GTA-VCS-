#!/usr/bin/env python3
"""JASH GTA VCS PortMaster: input/quit layer for RK3326 handhelds."""
import sys
p = sys.argv[1]
s = open(p, newline='').read()
assert '\r\n' not in s
def sub(old, new):
    global s
    assert s.count(old) == 1, "need exactly one: " + old[:70]
    s = s.replace(old, new)

sub('''// Linux handheld input and presentation for the GLES 2 GE backend (ARM's
// Mali-400 fbdev driver on the GA36-MB). There is no window: the backend
// owns the screen through EGL on /dev/fb0, and frames the GE did not draw
// (movies, screens the game writes to guest RAM) go to it as RGBA. SDL is
// used for the game controller only.''',
'''// Linux handheld input and presentation for the GLES 2 GE backend (JASH GTA
// VCS PortMaster: RK3326 handhelds under dArkOS and other PortMaster CFWs).
// The backend owns the screen (an SDL window with a GLES 2 context, created in
// ge_gpu_backend_gles2.cpp), and frames the GE did not draw (movies, screens
// the game writes to guest RAM) go to it as RGBA. This file reads the SDL game
// controller (the button layout comes from PortMaster's SDL_GAMECONTROLLERCONFIG)
// and answers the quit request: SDL_QUIT (SIGTERM, e.g. from gptokeyb's
// hotkey+start) or Select+Start held for VCS_QUIT_COMBO_MS (default 1000; 0
// turns the combo off).''')

sub('''struct InputState {
    std::mutex mutex;
    bool started{};''', '''std::atomic<bool> g_quit_requested{false};

// Select+Start held together for VCS_QUIT_COMBO_MS ask the game to quit.
// Independent of gptokeyb, so a launcher without it can still be left.
void update_quit_combo(std::uint32_t buttons) noexcept {
    static const long hold_ms = [] {
        const char *text = std::getenv("VCS_QUIT_COMBO_MS");
        if (text == nullptr || *text == '\\0') return 1000l;
        char *end = nullptr;
        const long value = std::strtol(text, &end, 10);
        return end != text && value >= 0 && value <= 60000 ? value : 1000l;
    }();
    static std::chrono::steady_clock::time_point held_since{};
    if (hold_ms == 0) return;
    const std::uint32_t combo = kPspSelect | kPspStart;
    if ((buttons & combo) != combo) {
        held_since = {};
        return;
    }
    const auto now = std::chrono::steady_clock::now();
    if (held_since.time_since_epoch().count() == 0) held_since = now;
    else if (now - held_since >= std::chrono::milliseconds(hold_ms)) g_quit_requested = true;
}

struct InputState {
    std::mutex mutex;
    bool started{};''')

sub('''// deflection: the GA36-MB's sticks reach only about two thirds of what its
// gamepad driver declares, so its start.sh sets 1.5. VCS_STICK_DEADZONE''',
    '''// deflection: a pad whose sticks do not reach the declared range can be
// compensated with a value above 1 (the launcher's default is 1.0).
// VCS_STICK_DEADZONE''')

sub('''    if (SDL_InitSubSystem(SDL_INIT_JOYSTICK | SDL_INIT_GAMECONTROLLER) != 0) {''',
    '''    // Pads on handhelds are read by polling, window focus does not matter.
    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS, "1");
    if (SDL_InitSubSystem(SDL_INIT_JOYSTICK | SDL_INIT_GAMECONTROLLER) != 0) {''')

sub('''    if (input.buttons != 0u || x != 0 || y != 0) vcs_prompt_note_input(true);
    cached = input;''', '''    if (input.buttons != 0u || x != 0 || y != 0) vcs_prompt_note_input(true);
    update_quit_combo(input.buttons);
    cached = input;''')

sub('''// Start+Select makes the launcher send SIGTERM (appctl stop-application);
// SDL's signal handler turns it into an SDL_QUIT event.
bool display_window_close_requested() {
    InputState &state = input_state();
    std::lock_guard<std::mutex> guard(state.mutex);
    return state.started && SDL_QuitRequested();
}''', '''// Quit: SDL_QUIT (SDL turns SIGTERM into one, which is what gptokeyb's
// hotkey+start sends through the launcher) or the Select+Start hold above.
// The event queue is drained here, so keyboard events from gptokeyb's virtual
// keyboard and window events cannot pile up unread.
bool display_window_close_requested() {
    if (g_quit_requested.load()) return true;
    InputState &state = input_state();
    std::lock_guard<std::mutex> guard(state.mutex);
    if (!state.started) return false;
    SDL_Event event;
    while (SDL_PollEvent(&event) != 0)
        if (event.type == SDL_QUIT) g_quit_requested = true;
    return g_quit_requested.load();
}''')
open(p, 'w', newline='').write(s)
print("ok")

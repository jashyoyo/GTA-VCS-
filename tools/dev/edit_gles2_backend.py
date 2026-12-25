#!/usr/bin/env python3
"""JASH GTA VCS PortMaster: swap the Mali-400 fbdev output of the GLES 2 GE
backend for an SDL2-created GLES 2 context (KMSDRM on RK3326 handhelds)."""
import re, sys
p = sys.argv[1]
s = open(p, newline='').read()
n_crlf = s.count('\r\n')
assert n_crlf == 0, "expected LF file"

def sub(old, new, count=1):
    global s
    assert s.count(old) >= 1, "missing: " + old[:70]
    if count == 1:
        assert s.count(old) == 1, "ambiguous (%d): %s" % (s.count(old), old[:70])
    s = s.replace(old, new)

# 1. header comment -------------------------------------------------------
sub('''// GE backend on OpenGL ES 2.0 for GPUs without Vulkan, written for ARM's
// closed Mali-400 driver (r6p2), whose only output is EGL on /dev/fb0.
// It follows the Vulkan backend's model: one render target (colour texture,
// depth renderbuffer, FBO) per PSP framebuffer address, the frame's draws
// replayed at the frame's end, and the display target scaled onto the screen.
// It only starts when /dev/mali exists (ARM's driver loaded, as under
// "glos-gpu run mali"); otherwise the software rasterizer stays active.
//''', '''// GE backend on OpenGL ES 2.0 for GPUs without Vulkan. The screen and the
// GLES 2 context come from SDL2 (JASH GTA VCS PortMaster: SDL's KMSDRM video
// driver on RK3326 handhelds, Mesa Panfrost or a vendor EGL), so the backend
// has no GPU-vendor or framebuffer-device dependency any more; the original
// Mali-400 fbdev output (goodluckOS) is gone.
// It follows the Vulkan backend's model: one render target (colour texture,
// depth renderbuffer, FBO) per PSP framebuffer address, the frame's draws
// replayed at the frame's end, and the display target scaled onto the screen.
// If SDL cannot give it a GLES 2 context the software rasterizer stays active.
//''')
sub("on the Mali-400 the driver work per frame is as large as the GE\n// work, so the two overlap.",
    "on small handheld GPUs the driver work per frame is as large as the GE\n// work, so the two overlap.")

# 2. includes -------------------------------------------------------------
sub('#include <fcntl.h>\n#include <linux/fb.h>\n#include <sys/ioctl.h>\n#include <unistd.h>\n',
    '#include <SDL.h>\n#include <unistd.h>\n')

# 3. FbdevWindow struct ---------------------------------------------------
sub('''// ARM's fbdev native window type (EGL/fbdev_window.h).
struct FbdevWindow {
    unsigned short width;
    unsigned short height;
};

''', '')

# 4. RenderState ----------------------------------------------------------
sub('''    EGLDisplay display{EGL_NO_DISPLAY};
    EGLSurface surface{EGL_NO_SURFACE};
    EGLContext context{EGL_NO_CONTEXT};
    // VCS_GLES_UPLOAD_THREAD: the upload thread's context (sharing context's
    // objects) and its pbuffer (none with EGL_KHR_surfaceless_context).''',
'''    // The screen and the GLES 2 context belong to SDL (SDL_GL_*); `display`
    // and `context` are the EGL handles behind them, read once after the
    // context was made, for the optional upload thread's shared context only
    // (EGL_NO_DISPLAY if SDL's GL is not EGL: that thread is then off).
    SDL_Window *sdl_window{nullptr};
    SDL_GLContext sdl_context{nullptr};
    bool sdl_video_started{false};
    EGLDisplay display{EGL_NO_DISPLAY};
    EGLContext context{EGL_NO_CONTEXT};
    // VCS_GLES_UPLOAD_THREAD: the upload thread's context (sharing context's
    // objects) and its pbuffer (none with EGL_KHR_surfaceless_context).''')
sub('    FbdevWindow window{};\n', '')

# 5. fbdev_size() ---------------------------------------------------------
sub('''bool fbdev_size(std::uint32_t &width, std::uint32_t &height) {
    const int fd = open("/dev/fb0", O_RDONLY);
    if (fd < 0) return false;
    fb_var_screeninfo info{};
    const bool ok = ioctl(fd, FBIOGET_VSCREENINFO, &info) == 0;
    close(fd);
    if (!ok || info.xres == 0u || info.yres == 0u) return false;
    width = info.xres;
    height = info.yres;
    return true;
}

''', '')

# 6. swap -----------------------------------------------------------------
sub('    eglSwapBuffers(r.display, r.surface);\n    const auto now = std::chrono::steady_clock::now();',
    '    SDL_GL_SwapWindow(r.sdl_window);  // KMSDRM: eglSwapBuffers plus the page flip\n    const auto now = std::chrono::steady_clock::now();')

# 7. render thread make-current / release ----------------------------------
sub('''    if (eglMakeCurrent(r.display, r.surface, r.surface, r.context) != EGL_TRUE)
        std::cerr << "[gles2] render thread: eglMakeCurrent failed 0x" << std::hex << eglGetError() << std::dec << '\\n';
''', '''    if (SDL_GL_MakeCurrent(r.sdl_window, r.sdl_context) != 0)
        std::cerr << "[gles2] render thread: SDL_GL_MakeCurrent failed: " << SDL_GetError() << '\\n';
''')
sub('''    destroy_gl_objects(r);
    eglMakeCurrent(r.display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
}''', '''    destroy_gl_objects(r);
    SDL_GL_MakeCurrent(r.sdl_window, nullptr);
}''')

# 8. teardown --------------------------------------------------------------
sub('''    if (r.display != EGL_NO_DISPLAY) {
        if (r.upload_context != EGL_NO_CONTEXT) eglDestroyContext(r.display, r.upload_context);
        if (r.upload_surface != EGL_NO_SURFACE) eglDestroySurface(r.display, r.upload_surface);
        if (r.context != EGL_NO_CONTEXT) eglDestroyContext(r.display, r.context);
        if (r.surface != EGL_NO_SURFACE) eglDestroySurface(r.display, r.surface);
        eglTerminate(r.display);
    }
    r.display = EGL_NO_DISPLAY;
    r.surface = EGL_NO_SURFACE;
    r.context = EGL_NO_CONTEXT;''', '''    if (r.display != EGL_NO_DISPLAY) {
        if (r.upload_context != EGL_NO_CONTEXT) eglDestroyContext(r.display, r.upload_context);
        if (r.upload_surface != EGL_NO_SURFACE) eglDestroySurface(r.display, r.upload_surface);
    }
    if (r.sdl_context != nullptr) SDL_GL_DeleteContext(r.sdl_context);  // owns the EGL context and display
    if (r.sdl_window != nullptr) SDL_DestroyWindow(r.sdl_window);
    if (r.sdl_video_started) SDL_QuitSubSystem(SDL_INIT_VIDEO);
    r.sdl_context = nullptr;
    r.sdl_window = nullptr;
    r.sdl_video_started = false;
    r.display = EGL_NO_DISPLAY;
    r.context = EGL_NO_CONTEXT;''')

# 9. create_backend: everything from the /dev/mali test to the first present
a = s.index('bool create_backend(Gles2State &s, std::string &error) {')
b = s.index('    r.depth24 = has_extension("GL_OES_depth24");')
new_head = '''bool create_backend(Gles2State &s, std::string &error) {
    RenderState &r = s.render;
    const InternalResolutionDimensions dims = resolve_internal_resolution(vcs_configuration().rendering);
    // VCS_GLES_SCALE=<25-100>: render the PSP frame at that percentage of the
    // internal resolution (fewer pixels for a fill-limited GPU).
    std::uint32_t scale = 100u;
    if (const char *text = std::getenv("VCS_GLES_SCALE"); text != nullptr && *text != '\\0')
        scale = std::clamp<std::uint32_t>(static_cast<std::uint32_t>(std::strtoul(text, nullptr, 10)), 25u, 100u);
    r.target_width = std::max<std::uint32_t>(1u, dims.width * scale / 100u);
    r.target_height = std::max<std::uint32_t>(1u, dims.height * scale / 100u);
    // VCS_GLES_VSYNC=0: swap without waiting for the vertical blank (VCS has no
    // vsync setting of its own; the game paces itself to the PSP's vblank).
    const char *vsync = std::getenv("VCS_GLES_VSYNC");
    r.vsync = vsync == nullptr || *vsync == '\\0' || std::strcmp(vsync, "0") != 0;

    // The screen: an SDL window with a GLES 2 context. SDL picks the video
    // driver itself (KMSDRM on the handhelds; SDL_VIDEODRIVER overrides).
    if (SDL_InitSubSystem(SDL_INIT_VIDEO) != 0) {
        error = std::string("SDL video init failed: ") + SDL_GetError();
        return false;
    }
    r.sdl_video_started = true;
    SDL_GL_ResetAttributes();
    SDL_GL_SetAttribute(SDL_GL_CONTEXT_PROFILE_MASK, SDL_GL_CONTEXT_PROFILE_ES);
    SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 2);
    SDL_GL_SetAttribute(SDL_GL_CONTEXT_MINOR_VERSION, 0);
    SDL_GL_SetAttribute(SDL_GL_RED_SIZE, 8);
    SDL_GL_SetAttribute(SDL_GL_GREEN_SIZE, 8);
    SDL_GL_SetAttribute(SDL_GL_BLUE_SIZE, 8);
    SDL_GL_SetAttribute(SDL_GL_DEPTH_SIZE, 0);  // the PSP frames are drawn in FBOs; the screen only gets the scaled picture
    SDL_GL_SetAttribute(SDL_GL_DOUBLEBUFFER, 1);
    r.sdl_window = SDL_CreateWindow("JASH GTA VCS", SDL_WINDOWPOS_UNDEFINED, SDL_WINDOWPOS_UNDEFINED, 640, 480,
                                    SDL_WINDOW_OPENGL | SDL_WINDOW_FULLSCREEN_DESKTOP | SDL_WINDOW_SHOWN);
    if (r.sdl_window == nullptr) {
        error = std::string("SDL_CreateWindow failed: ") + SDL_GetError();
        return false;
    }
    SDL_ShowCursor(SDL_DISABLE);
    r.sdl_context = SDL_GL_CreateContext(r.sdl_window);
    if (r.sdl_context == nullptr) {
        error = std::string("SDL_GL_CreateContext (GLES 2) failed: ") + SDL_GetError();
        return false;
    }
    if (SDL_GL_MakeCurrent(r.sdl_window, r.sdl_context) != 0) {
        error = std::string("SDL_GL_MakeCurrent failed: ") + SDL_GetError();
        return false;
    }
    int drawable_width = 0;
    int drawable_height = 0;
    SDL_GL_GetDrawableSize(r.sdl_window, &drawable_width, &drawable_height);
    if (drawable_width <= 0 || drawable_height <= 0) SDL_GetWindowSize(r.sdl_window, &drawable_width, &drawable_height);
    if (drawable_width <= 0 || drawable_height <= 0) {
        error = "SDL gave a window of no size";
        return false;
    }
    r.screen_width = static_cast<std::uint32_t>(drawable_width);
    r.screen_height = static_cast<std::uint32_t>(drawable_height);
    // The EGL handles behind SDL's context (for the upload thread's shared
    // context only). Read while the context is current on this thread.
    r.display = eglGetCurrentDisplay();
    r.context = eglGetCurrentContext();
    if (SDL_GL_SetSwapInterval(r.vsync ? 1 : 0) != 0 && r.vsync)
        std::cerr << "[gles2] vsync not available: " << SDL_GetError() << '\\n';
'''
s = s[:a] + new_head + s[b:]

# the present-program failure path and first swap
sub('''    if (!link_program(r.present_program, kPresentVertex, kPresentFragment, error)) {
        eglMakeCurrent(r.display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
        return false;
    }
    glClearColor(0.0f, 0.0f, 0.0f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT);
    eglSwapBuffers(r.display, r.surface);''', '''    if (!link_program(r.present_program, kPresentVertex, kPresentFragment, error)) {
        SDL_GL_MakeCurrent(r.sdl_window, nullptr);
        return false;
    }
    glClearColor(0.0f, 0.0f, 0.0f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT);
    SDL_GL_SwapWindow(r.sdl_window);''')

# program-binary entry points through SDL's loader
sub('''PFNGLGETPROGRAMBINARYOESPROC>(
                eglGetProcAddress("glGetProgramBinaryOES"));''', '''PFNGLGETPROGRAMBINARYOESPROC>(
                SDL_GL_GetProcAddress("glGetProgramBinaryOES"));''')
sub('''PFNGLPROGRAMBINARYOESPROC>(
                eglGetProcAddress("glProgramBinaryOES"));''', '''PFNGLPROGRAMBINARYOESPROC>(
                SDL_GL_GetProcAddress("glProgramBinaryOES"));''')

# startup banner
sub('''    std::cout << "[gles2] EGL " << major << '.' << minor << " on fbdev " << r.screen_width << 'x'
              << r.screen_height << ", " << reinterpret_cast<const char *>(glGetString(GL_RENDERER))''',
    '''    std::cout << "[gles2] SDL " << SDL_GetCurrentVideoDriver() << " " << r.screen_width << 'x'
              << r.screen_height << ", " << reinterpret_cast<const char *>(glGetString(GL_RENDERER))
              << ", " << reinterpret_cast<const char *>(glGetString(GL_VERSION))''')

# hand the context to the render thread
sub('''    // The render thread owns the context from here on.
    eglMakeCurrent(r.display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);''',
    '''    // The render thread owns the context from here on.
    SDL_GL_MakeCurrent(r.sdl_window, nullptr);''')

sub('"GLES2 GE backend active (ARM Mali fbdev)"', '"GLES2 GE backend active (SDL2 GLES 2 context)"')
open(p, 'w', newline='').write(s)
print("ok")

"""This example creates a GLCanvas with wxPython and hands the graphic
context to pyglet. Pyglet.gl draws a colored triangle. Uses code from
pyglet examples, wxPython examples, and amengede/getIntoGameDev
pyOpenGL series.

Sources:
- GitHub: https://github.com/amengede/getIntoGameDev/blob/main/pyopengl/02%20-%20triangle/finished/triangle.py
- GitHub: https://github.com/tartley/gltutpy/blob/master/t01.hello-triangle/HelloTriangle.py#L76
"""

import time
import wx
from wx import glcanvas
import pyglet
pyglet.options['debug_gl'] = True
pyglet.options['shadow_window'] = False
from pyglet.gl.gl import *
import ctypes
import numpy as np


class Triangle:
    """A class representing a colored triangle in OpenGL."""

    def __init__(self):
        """Initialize a triangle with vertex positions and colors.

        Creates a vertex array object (VAO) and vertex buffer object (VBO)
        for a triangle with specified positions and RGB colors.
        """
        # x, y, z, r, g, b
        vertices = (
            -0.5, -0.5, 0.0, 1.0, 0.3, 0.0,
             0.5, -0.5, 0.0, 0.7, 0.9, 0.0,
             0.0,  0.5, 0.0, 0.1, 0.3, 0.5
        )
        vertices = np.array(vertices, dtype=np.float32)
        # Convert the array to GLfloat for OpenGL
        array_type = GLfloat * len(vertices)
        vertices_gl = array_type(*vertices)

        self.vertex_count = 3

        # Vertex array object
        self.vao = GLuint(0)
        glGenVertexArrays(1, self.vao)
        glBindVertexArray(self.vao)
        # Vertex buffer object
        self.vbo = GLuint(0)
        glGenBuffers(1, self.vbo)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices_gl,
                     GL_STATIC_DRAW)

        glEnableVertexAttribArray(0)  # Vertex position
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 24, 0)

        glEnableVertexAttribArray(1)  # Vertex color
        glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 24, 12)

    def arm_for_drawing(self) -> None:
        """Prepare the triangle for drawing by binding its VAO."""
        glBindVertexArray(self.vao)

    def draw(self) -> None:
        """Draw the triangle using OpenGL draw call."""
        glDrawArrays(GL_TRIANGLES, 0, self.vertex_count)

    def destroy(self) -> None:
        """Free allocated OpenGL resources.

        Deletes the VAO and VBO associated with the triangle.
        """
        glDeleteVertexArrays(1, self.vao)
        glDeleteBuffers(1, self.vbo)


class MyCanvasBase(glcanvas.GLCanvas):
    """Create an OpenGL canvas and context using wxPython."""

    def __init__(self, parent, status_text: wx.StaticText):
        """Initialize the GLCanvas with display attributes.

        Args:
            parent: The parent wxPython window or frame.
            status_text: wx.StaticText object to display FPS and frametime.
        """
        sampling = True
        # Canvas attributes
        disp_attrs = wx.glcanvas.GLAttributes()
        # Set a 24-bit depth buffer and activate double buffering
        disp_attrs.PlatformDefaults().DoubleBuffer().Depth(24)
        if sampling:
            disp_attrs.SampleBuffers(1).Samplers(4)
        disp_attrs.EndList()
        glcanvas.GLCanvas.__init__(self, parent, disp_attrs, -1)

        self.wx_context = None  # Defer context creation
        # (avoid "wx._core.wxAssertionError: C++ assertion ""xid""
        #   failed at ./src/unix/glx11.cpp(584) in SetCurrent(): window
        #   must be shown" on linux)
        self.pyg_context = None
        self.init = False
        self.parent = parent
        self.status_text = status_text
        self.aspect = 1.0

        # Initial mouse position
        self.lastx = self.x = 30
        self.lasty = self.y = 30
        self.size = None
        self.Bind(wx.EVT_ERASE_BACKGROUND, self.on_erase_background)
        self.Bind(wx.EVT_SIZE, self.on_size)
        self.Bind(wx.EVT_PAINT, self.on_paint)
        self.Bind(wx.EVT_LEFT_DOWN, self.on_mouse_down)
        self.Bind(wx.EVT_LEFT_UP, self.on_mouse_up)
        self.Bind(wx.EVT_MOTION, self.on_mouse_motion)

    def get_aspect(self):
        """Get the aspect ratio of the canvas.

        Returns:
            float: The aspect ratio (width/height) of the canvas.
        """
        return self.aspect

    def on_erase_background(self, event):
        """Handle the erase background event.

        Args:
            event: The wx.EVT_ERASE_BACKGROUND event.
        """
        pass  # Do nothing to avoid flashing on MSW

    def on_size(self, event):
        """Handle the resize event.

        Args:
            event: The wx.EVT_SIZE event.
        """
        wx.CallAfter(self.do_set_viewport)
        event.Skip()

    def do_set_viewport(self):
        """Set the OpenGL viewport based on canvas size."""
        size = self.size = self.GetClientSize() * self.GetContentScaleFactor()
        self.aspect = size.width / size.height
        if self.wx_context:  # Ensure context exists
            self.SetCurrent(self.wx_context)
            glViewport(0, 0, size.width, size.height)

    def on_paint(self, event):
        """Handle the paint event and initialize OpenGL if needed.

        Args:
            event: The wx.EVT_PAINT event.
        """
        if not self.wx_context:
            # Create context when window is shown
            cxt_attrs = glcanvas.GLContextAttrs()
            cxt_attrs.PlatformDefaults().CoreProfile().MajorVersion(3).\
                MinorVersion(3).EndList()
            self.wx_context = glcanvas.GLContext(self, ctxAttrs=cxt_attrs)
        self.SetCurrent(self.wx_context)

        if not self.init:
            self.init_gl(self.status_text)
            self.init = True
        self.on_draw()

    def on_mouse_down(self, event):
        """Handle mouse button down event.

        Args:
            event: The wx.EVT_LEFT_DOWN event.
        """
        if self.HasCapture():
            self.ReleaseMouse()
        self.CaptureMouse()
        self.x, self.y = self.lastx, self.lasty = event.GetPosition()

    def on_mouse_up(self, event):
        """Handle mouse button up event.

        Args:
            event: The wx.EVT_LEFT_UP event.
        """
        if self.HasCapture():
            self.ReleaseMouse()

    def on_mouse_motion(self, event):
        """Handle mouse motion event.

        Args:
            event: The wx.EVT_MOTION event.
        """
        if event.Dragging() and event.LeftIsDown():
            self.lastx, self.lasty = self.x, self.y
            self.x, self.y = event.GetPosition()
            self.Refresh(False)


class Canvas(MyCanvasBase):
    """Use the OpenGL canvas to render the triangle."""

    def init_gl(self, status_text: wx.StaticText):
        """Initialize the OpenGL context and assets.

        Args:
            status_text: wx.StaticText object to display FPS and frametime.
        """
        self.fps_status = status_text
        self.last_time = 0
        self.sh_program = None
        self.triangle = None

        # Feed the wx context to pyglet by giving it the currently activated context
        # Set up pyglet context after wx context is set
        # pyglet needs have a canvas so we define our new wx canvas
        self.pyg_context = pyglet.gl.Context(pyglet.gl.current_context)
        self.pyg_context.canvas = self
        self.pyg_context.set_current()

        # Background color
        COL_BG = (96, 147, 172)
        glClearColor(COL_BG[0] / 255, COL_BG[1] / 255, COL_BG[2] / 255, 1)

        # Enable depth testing and face culling (not needed in this example)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE)

        self._create_assets()
        self.do_set_viewport()

    def on_draw(self):
        """Draw the scene, clear buffers, and swap frames."""
        # Clear color and depth buffers.
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        # Activate the compiled shader program for use
        glUseProgram(self.sh_program)
        aspect_ratio = self.get_aspect()
        glUniform1f(glGetUniformLocation(self.sh_program, b'aspect'),
                    aspect_ratio)

        # Activate the vertex array buffer for the objects to draw
        self.triangle.arm_for_drawing()
        self.triangle.draw()

        # Swap the currently shown frame with the prepared new frame
        self.SwapBuffers()

        # Approximate how long the frame took
        self.calc_frametime()

    def _create_assets(self) -> None:
        """Create all assets needed for drawing.

        Initializes the triangle and shader program.
        """
        # A triangle object (vertices and colors)
        self.triangle = Triangle()

        # Shader program
        vert_filepath = "shaders/vertex.glsl"
        frag_filepath = "shaders/fragment.glsl"
        self.sh_program = self.create_shader_program(vert_filepath,
                                                     frag_filepath)

    def compile_shader(self, filepath: str, shader_type: type) -> int:
        """Compile an OpenGL shader from a file.

        Args:
            filepath: Path to the shader source file.
            shader_type: Type of shader (e.g., GL_VERTEX_SHADER).

        Returns:
            int: Handle to the compiled shader object.
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            shader_src = f.read()

        b_src = shader_src.encode('utf-8')
        src_len = ctypes.c_int(len(b_src))
        src_pointer = ctypes.cast(ctypes.c_char_p(b_src),
                                  ctypes.POINTER(ctypes.c_char))

        shader_id = glCreateShader(shader_type)
        glShaderSource(shader_id, 1, src_pointer, src_len)
        glCompileShader(shader_id)

        return shader_id

    def create_shader_program(self, vertex_filepath: str,
                             fragment_filepath: str) -> int:
        """Compile and link vertex and fragment shaders into a program.

        Args:
            vertex_filepath: Path to the vertex shader source file.
            fragment_filepath: Path to the fragment shader source file.

        Returns:
            int: Handle to the created shader program.
        """
        # Create and compile the shader objects
        vert_sh_id = self.compile_shader(vertex_filepath, GL_VERTEX_SHADER)
        frag_sh_id = self.compile_shader(fragment_filepath, GL_FRAGMENT_SHADER)

        # Link the shaders into one program
        program_id = glCreateProgram()
        glAttachShader(program_id, vert_sh_id)
        glAttachShader(program_id, frag_sh_id)
        glLinkProgram(program_id)

        # Shader objects no longer needed
        glDetachShader(program_id, vert_sh_id)
        glDetachShader(program_id, frag_sh_id)

        return program_id

    def calc_frametime(self) -> None:
        """Calculate frametime and framerate, update status text."""
        current_time = time.time_ns()
        frametime = (current_time - self.last_time) / 1000000
        if frametime > 1000:
            frametime = 10
        framerate = int(1000 / frametime)
        self.last_time = current_time
        self.fps_status.SetLabel(f"Frametime: {frametime:.3f} ms, FPS: {framerate}")

    def destroy(self) -> None:
        """Clean up OpenGL resources before closing.

        Frees the triangle and shader program resources.
        """
        if self.triangle:
            self.triangle.destroy()
        if self.sh_program:
            glDeleteProgram(self.sh_program)


class OpenGLDemoWindow(wx.Frame):
    """Creates the basic window with UI elements that hosts the GLCanvas.
    """

    def __init__(self):
        # Initialize the window with a canvas and UI elements.
        super().__init__(parent=None,
                         title='OpenGL 01: Triangle',
                         size=(480, 390))

        topsizer = wx.BoxSizer(wx.VERTICAL)
        footer_sizer = wx.BoxSizer(wx.HORIZONTAL)

        fps_status = wx.StaticText(self, -1, "Frametime will be shown here.",
                                   style=wx.ST_ELLIPSIZE_END)
        footer_sizer.Add(fps_status, 1, wx.ALL, 12)
        footer_sizer.AddStretchSpacer(1)

        self.canvas = Canvas(self, fps_status)
        topsizer.Add(self.canvas, 1, wx.EXPAND)
        topsizer.Add(footer_sizer, 0, wx.EXPAND)

        close_button = wx.Button(self, wx.ID_CLOSE)
        footer_sizer.Add(close_button, 0, wx.ALL, 12)
        close_button.Bind(wx.EVT_BUTTON, self.on_close)

        self.SetSizer(topsizer)
        self.SetMinClientSize((312, 72))
        self.CenterOnScreen()
        self.Show(True)

    def on_close(self, event):
        """Clean up before closing the window.

        Args:
            event: The wx.EVT_BUTTON event.
        """
        self.canvas.destroy()
        self.Close()


if __name__ == '__main__':
    app = wx.App()
    frame = OpenGLDemoWindow()
    app.MainLoop()

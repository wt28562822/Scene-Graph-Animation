import glfw
import glfw.GLFW as GLFW_CONSTANTS
import numpy as np
import ctypes
import pyrr
from OpenGL.GL import *
from OpenGL.GL.shaders import compileProgram, compileShader
from PIL import Image

# Set up shader vertex and fragment
vertex_shader_source = '''
#version 330 core

layout (location=0) in vec3 vertexPos;
layout (location=1) in vec2 vertexTexCoord;

uniform mat4 model;
uniform mat4 view;
uniform mat4 projection;

out vec2 fragmentTexCoord;

void main()
{
    gl_Position = projection * view * model * vec4(vertexPos, 1.0);
    fragmentTexCoord = vertexTexCoord;
}
'''

fragment_shader_source = '''
#version 330 core

in vec2 fragmentTexCoord;

out vec4 color;

uniform sampler2D imageTexture;

void main()
{
    color = texture(imageTexture, fragmentTexCoord);
}
'''

SCREEN_WIDTH = 1800
SCREEN_HEIGHT = 1350

# Initialize and set up GLFW
def initialize_glfw():

    glfw.init()
    glfw.window_hint(GLFW_CONSTANTS.GLFW_CONTEXT_VERSION_MAJOR, 3)
    glfw.window_hint(GLFW_CONSTANTS.GLFW_CONTEXT_VERSION_MINOR, 3)
    glfw.window_hint(
        GLFW_CONSTANTS.GLFW_OPENGL_PROFILE, 
        GLFW_CONSTANTS.GLFW_OPENGL_CORE_PROFILE
    )
    glfw.window_hint(
        GLFW_CONSTANTS.GLFW_OPENGL_FORWARD_COMPAT, 
        GLFW_CONSTANTS.GLFW_TRUE
    )
    glfw.window_hint(GLFW_CONSTANTS.GLFW_DOUBLEBUFFER, GL_FALSE)

    window = glfw.create_window(SCREEN_WIDTH, SCREEN_HEIGHT, "CG HW3", None, None)
    glfw.make_context_current(window)
    glfw.set_input_mode(
        window,
        GLFW_CONSTANTS.GLFW_CURSOR,
        GLFW_CONSTANTS.GLFW_CURSOR_HIDDEN
    )
    glfw.set_window_title(window, "Scene Graph Animation (mouse for rotation/ WASD for translation)- 1.Texture  2.Camera rotation/translation  3.Move in circle")

    return window

# Initialize Cube with position, rotation of xyz-aixs, and movement boolean
class Cube:

    def __init__(self, position, eulers, adjust):
        
        self.position = np.array(position, dtype = np.float32)
        self.eulers = np.array(eulers, dtype = np.float32)
        self.adjust = adjust

class Player:

    def __init__(self, position):
        
        self.position = np.array(position, dtype = np.float32)
        self.theta = 0 # Horizontal angle of the player's view (in degrees)
        self.phi = 0   # Vertical angle of the player's view (in degrees)
        self.update_vectors()
    
    # Updates the direction vectors (forwards, right, up)
    def update_vectors(self):

        # Calculate the forwards vector representing the direction the player is facing
        self.forwards = np.array(
            [
                np.cos(np.deg2rad(self.theta)) * np.cos(np.deg2rad(self.phi)),
                np.sin(np.deg2rad(self.theta)) * np.cos(np.deg2rad(self.phi)),
                np.sin(np.deg2rad(self.phi))
            ]
        )
        
        globalUp = np.array([0, 0, 1], dtype = np.float32)

        # Calculate the right vector (perpendicular to the forwards vector in the horizontal plane)
        self.right = np.cross(self.forwards, globalUp)
        # Calculate the up vector (perpendicular to both forwards and right vectors)
        self.up = np.cross(self.right, self.forwards)

class Scene:

    def __init__(self):
        
        # set cubes 
        self.cubes = [
        # Body
            Cube(position = [7, 0, 7], eulers = [0, 0, 0], adjust = True),
        # anterior-left Leg-Foot
            Cube(position = [5, 2, 3], eulers = [0, 0, 0], adjust = True),
            Cube(position = [5, 2, 1], eulers = [45, 0, 0], adjust = True),
        # anterior-right Leg-Foot
            Cube(position = [9, 2, 3], eulers = [0, 0, 0], adjust = True),
            Cube(position = [9, 2, 1], eulers = [45, 0, 0], adjust = True),
        # posterior-left Leg-Foot
            Cube(position = [5, -2, 3], eulers = [0, 0, 0], adjust = True),
            Cube(position = [5, -2, 1], eulers = [45, 0, 0], adjust = True),
        # posterior-right Leg-Foot
            Cube(position = [9, -2, 3], eulers = [0, 0, 0], adjust = True),
            Cube(position = [9, -2, 1], eulers = [45, 0, 0], adjust = True),
        # Head
            Cube(position = [7, 5, 7], eulers = [0, 0, 0], adjust = True),
        # Tail
            Cube(position = [7, -4, 7], eulers = [0, 0, 0], adjust = True)
        ]
        # cube showed in view position
        self.player = Player(position = [-4, 0, 6])

        self.time_elapsed = 0.0
        self.max_amplitude = 8.0  # Maximum amplitude of the oscillation
        self.oscillation_speed = 0.01  # Speed of the oscillation
        # Save the original position
        self.initial_positions_x = [cube.position[0] for cube in self.cubes]
        self.initial_positions_y = [cube.position[1] for cube in self.cubes]

    def update(self, rate):
        # Update time elapsed
        self.time_elapsed += rate

        # Calculate the displacement using sin and cos wave
        displacement_x = self.max_amplitude * np.cos(self.oscillation_speed * self.time_elapsed)
        displacement_y = self.max_amplitude * np.sin(self.oscillation_speed * self.time_elapsed)

        # Update cubes' position and rotation
        for i, cube in enumerate(self.cubes):
            
            # Move in circle
            cube.position[0] = self.initial_positions_x[i] + displacement_x
            cube.position[1] = self.initial_positions_y[i] + displacement_y

            if i == 1 or i == 5:
                if cube.adjust:
                    cube.eulers[0] += 0.8 * rate
                else:
                    cube.eulers[0] -= 0.8 * rate
                if cube.eulers[0] >= 45:
                    cube.adjust = False
                elif cube.eulers[0] <= -45:
                    cube.adjust = True
            
            if i == 3 or i == 7:
                if cube.adjust:
                    cube.eulers[0] -= 0.8 * rate
                else:
                    cube.eulers[0] += 0.8 * rate
                if cube.eulers[0] <= -45:
                    cube.adjust = False
                elif cube.eulers[0] >= 45:
                    cube.adjust = True

    # For kerboard move: move the player in the scene based on the provided position change
    def move_player(self, dPos):
        
        dPos = np.array(dPos, dtype = np.float32)
        self.player.position += dPos
    
    # For mouse move : rotate the player's viewpoint in the scene
    def spin_player(self, dTheta, dPhi):

        self.player.theta += dTheta
        if self.player.theta > 360:
            self.player.theta -= 360
        elif self.player.theta < 0:
            self.player.theta += 360

        self.player.phi = min(
            90, max(-90, self.player.phi + dPhi)
        )
        self.player.update_vectors()

class App:
    
    def __init__(self, window):

        # Initialize the application by setting up the window, renderer, and scene
        self.window = window
        self.window = window
        self.renderer = GraphicsEngine()
        self.scene = Scene()

        # Initialize variables for framerate calculation
        self.lastTime = glfw.get_time()
        self.currentTime = 0
        self.numFrames = 0
        self.frameTime = 0

        # Define keyboard-based movement
        self.walk_offset_lookup = {
            1: 0,
            2: 90,
            3: 45,
            4: 180,
            6: 135,
            7: 90,
            8: 270,
            9: 315,
            11: 0,
            12: 225,
            13: 270,
            14: 180
        }

        # Start the main loop of the application
        self.mainLoop()
    
    # The main loop of the application responsible for handling events, updating the scene, and rendering
    def mainLoop(self):
        
        running = True
        while(running):
            # Check for window close or esc key press
            if glfw.window_should_close(self.window) \
                or glfw.get_key(self.window, GLFW_CONSTANTS.GLFW_KEY_ESCAPE) == GLFW_CONSTANTS.GLFW_PRESS:

                running = False
            
            self.handleKeys()
            self.handleMouse()

            glfw.poll_events()

            # Update the scene based on elapsed time
            self.scene.update(self.frameTime / 16.7)

            # Render the scene using the renderer
            self.renderer.render(self.scene)

            #timing
            self.calculateFramerate()
        self.quit()

    # Handle keyboard input for movement
    def handleKeys(self):
        
        combo = 0
        directionModifier = 0

        if glfw.get_key(self.window, GLFW_CONSTANTS.GLFW_KEY_W) == GLFW_CONSTANTS.GLFW_PRESS:
            combo += 1
        if glfw.get_key(self.window, GLFW_CONSTANTS.GLFW_KEY_A) == GLFW_CONSTANTS.GLFW_PRESS:
            combo += 2
        if glfw.get_key(self.window, GLFW_CONSTANTS.GLFW_KEY_S) == GLFW_CONSTANTS.GLFW_PRESS:
            combo += 4
        if glfw.get_key(self.window, GLFW_CONSTANTS.GLFW_KEY_D) == GLFW_CONSTANTS.GLFW_PRESS:
            combo += 8
        
        if combo in self.walk_offset_lookup:
            directionModifier = self.walk_offset_lookup[combo]
            dPos = [
                0.1 * self.frameTime / 16.7 * np.cos(np.deg2rad(self.scene.player.theta + directionModifier)),
                0.1 * self.frameTime / 16.7 * np.sin(np.deg2rad(self.scene.player.theta + directionModifier)),
                0
            ]
            self.scene.move_player(dPos)

    # Handle mouse input for player viewpoint rotation
    def handleMouse(self):
        (x,y) = glfw.get_cursor_pos(self.window)
        rate = self.frameTime / 16.7
        theta_increment = rate * ((SCREEN_WIDTH/2) - x)
        phi_increment = rate * ((SCREEN_HEIGHT/2) - y)
        self.scene.spin_player(theta_increment, phi_increment)
        glfw.set_cursor_pos(self.window, SCREEN_WIDTH/2, SCREEN_HEIGHT/2)

    # Calculate and update the framerate of the application
    def calculateFramerate(self):
        
        self.currentTime = glfw.get_time()
        delta = self.currentTime - self.lastTime
        if delta >=1:
            framerate = max(1, int(self.numFrames/delta))
            self.lastTime = self.currentTime
            self.numFrames = -1
            self.frameTime = float(1000.0/max(1, framerate))
        self.numFrames += 1

    # Clean up and quit the application
    def quit(self):
        self.renderer.quit()

class GraphicsEngine:
    
    # Initialize the graphics engine by setting up the required resources and OpenGL configurations
    def __init__(self):
        
        # Load fur texture and cube mesh
        self.fur_texture = Material("texture/fur.png")
        self.cube_mesh = CubeMesh("models/cube.obj")

        #initialize openGL
        glClearColor(0.1, 0.1, 0.1, 1)
        glEnable(GL_DEPTH_TEST)

        # Create shaders using vertex and fragment shader sources
        self.shader = self.createShader(vertex_shader_source, fragment_shader_source)
        glUseProgram(self.shader)

        glUniform1i(glGetUniformLocation(self.shader, "imageTexture"), 0)

        projection_transform = pyrr.matrix44.create_perspective_projection(
            fovy = 45, 
            aspect = SCREEN_WIDTH/SCREEN_HEIGHT,
            near = 0.1, 
            far = 100, 
            dtype = np.float32
        )
        glUniformMatrix4fv(
            glGetUniformLocation(self.shader, "projection"),
            1, GL_FALSE, projection_transform
        )
        self.modelMatrixLocation = glGetUniformLocation(self.shader, "model")
        self.viewMatrixLocation = glGetUniformLocation(self.shader, "view")

        
    # Create a shader program using the provided vertex and fragment shader sources
    def createShader(self, vertex_source, fragment_source):
        
        # Compile the shaders and link them into a shader program
        shader = compileProgram(
            compileShader(vertex_source, GL_VERTEX_SHADER),
            compileShader(fragment_source, GL_FRAGMENT_SHADER)
        )

        return shader

    # Render the scene using the provided scene object
    def render(self, scene):
        # Refresh screen by clearing the buffers
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        glUseProgram(self.shader)
        
        # Set the view matrix based on the player's position and orientation
        view_transform = pyrr.matrix44.create_look_at(
            eye = scene.player.position,
            target = scene.player.position + scene.player.forwards,
            up = scene.player.up,
            dtype = np.float32
        )
        glUniformMatrix4fv(self.viewMatrixLocation, 1, GL_FALSE, view_transform)
        
        # Activate and bind the fur texture
        self.fur_texture.use()
        glBindVertexArray(self.cube_mesh.vao)
        
        # Iterate the cubes in the scene and render them
        for i, cube in enumerate(scene.cubes): 
            model_transform = pyrr.matrix44.create_identity(dtype = np.float32)
            
            if i == 0:
                model_transform = pyrr.matrix44.multiply(
                    model_transform,
                    pyrr.matrix44.create_from_scale(np.array([3.0, 3.0, 3.0]), dtype = np.float32)  # Body scale 3 times
                )

            if i == 1 or i == 3 or i == 5 or i == 7:
                # Translate the leg cube to the new rotation center (joint to the body cube)
                translate_to_new_center = pyrr.matrix44.create_from_translation(np.array([0, 0, -1], dtype=np.float32))
                model_transform = pyrr.matrix44.multiply(model_transform, translate_to_new_center)

                # Apply rotation around the new center
                model_transform = pyrr.matrix44.multiply(
                    model_transform,
                    pyrr.matrix44.create_from_eulers(np.radians(cube.eulers), dtype=np.float32)
                )

                # Translate the cube back to its original position
                translate_back = pyrr.matrix44.create_from_translation(np.array([0, 0, 1], dtype=np.float32))
                model_transform = pyrr.matrix44.multiply(model_transform, translate_back)
            
            if i == 2 or i == 4 or i == 6 or i == 8:
                
                # Translate the foot cube to the new rotation center (joint to the leg cube)
                translate_to_new_center = pyrr.matrix44.create_from_translation(np.array([0, 0, -1], dtype=np.float32))
                model_transform = pyrr.matrix44.multiply(model_transform, translate_to_new_center)

                # Apply rotation around the new center
                model_transform = pyrr.matrix44.multiply(
                    model_transform,
                    pyrr.matrix44.create_from_eulers(np.radians(cube.eulers), dtype=np.float32)
                )

                # Translate the cube back to its original position
                translate_back = pyrr.matrix44.create_from_translation(np.array([0, 0, 1], dtype=np.float32))
                model_transform = pyrr.matrix44.multiply(model_transform, translate_back)

                # Calculate the translation to the rotation center of leg cube (to follow the move of its parent leg cube)
                translation_to_center = pyrr.matrix44.create_from_translation(np.array([0, 0, -3], dtype=np.float32))
                model_transform = pyrr.matrix44.multiply(model_transform, translation_to_center)

                # Apply the rotation around the new center
                model_transform = pyrr.matrix44.multiply(
                    model_transform,
                    pyrr.matrix44.create_from_eulers(np.radians(scene.cubes[i-1].eulers), dtype=np.float32)
                )

                # Translate back to the original position 
                translation_back = pyrr.matrix44.create_from_translation(np.array([0, 0, 3], dtype=np.float32))
                model_transform = pyrr.matrix44.multiply(model_transform, translation_back)

            if i == 9:
                model_transform = pyrr.matrix44.multiply(
                    model_transform,
                    pyrr.matrix44.create_from_scale(np.array([2.0, 2.0, 2.0]),  dtype = np.float32) # Head scale 2 times
                )

            model_transform = pyrr.matrix44.multiply(
               model_transform,
               pyrr.matrix44.create_from_translation(np.array(cube.position), dtype = np.float32)
            )
            
            model_transform = pyrr.matrix44.multiply(
               model_transform,
               pyrr.matrix44.create_from_scale(np.array([0.5, 0.5, 0.5]), dtype = np.float32) # Model scale 0.5 time
            )

            # Set the model matrix uniform in the shader program
            glUniformMatrix4fv(self.modelMatrixLocation, 1, GL_FALSE, model_transform)
            glDrawArrays(GL_TRIANGLES, 0, self.cube_mesh.vertex_count)
        
        glFlush()

    # Clean up resources used by the graphics engine
    def quit(self):
        self.cube_mesh.destroy()
        self.fur_texture.destroy()
        glDeleteProgram(self.shader)

# Load cube.obj
class CubeMesh:

    def __init__(self, filename):
        # Initialize the CubeMesh by loading a mesh from cube.obj
        #x, y, z, s, t, nx, ny, nz
        vertices = self.loadMesh(filename)
        self.vertex_count = len(vertices) // 8
        vertices = np.array(vertices, dtype=np.float32)

        # Generate Vertex Array Object (VAO) and Vertex Buffer Object (VBO)
        self.vao = glGenVertexArrays(1)
        glBindVertexArray(self.vao)
        self.vbo = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
        
        # Define vertex attribute pointers for position and texture coordinates
        # AttribArray[0] is position
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(0))
        # AttribArray[1] is texture coordinate
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(12))

     # Load the mesh data from cube.obj file and parse it to extract vertices, texture coordinates, and normal vectors
    def loadMesh(self, filename: str) -> list[float]:
        
        v, vt, vn = [], [], []
        vertices = []
    
        with open(filename, "r") as file:

            line = file.readline()
            while line:
                
                words = line.split(" ")
                if words[0] == "v":
                    v.append(self.read_vertex_data(words))
                elif words[0] == "vt":
                    vt.append(self.read_texcoord_data(words))
                elif words[0] == "vn":
                    vn.append(self.read_normal_data(words))
                elif words[0] == "f":
                    self.read_face_data(words, v, vt, vn, vertices)
                line = file.readline()

        return vertices

    # Process vertex data from the words list and return a list of vertex coordinates
    def read_vertex_data(self, words: list[str]) -> list[float]:

        return[
            float(words[1]),
            float(words[2]),
            float(words[3])
        ]

    # Process texture coordinate data from the words list and return a list of texture coordinates
    def read_texcoord_data(self, words: list[str]) -> list[float]:

        return[
            float(words[1]),
            float(words[2])
        ]

    # Process normal data from the words list and return a list of normal vectors
    def read_normal_data(self, words: list[str]) -> list[float]:

        return[
            float(words[1]),
            float(words[2]),
            float(words[3])
        ]

    # Process face data from the words list and construct vertices for rendering
    def read_face_data(
            self, words: list[str], 
            v: list[list[float]], 
            vt: list[list[float]], 
            vn: list[list[float]],
            vertices: list[float]) -> None:
        
        triangleCount = len(words) - 3
        
        for i in  range(triangleCount):
            self.make_corner(words[1], v, vt, vn, vertices)
            self.make_corner(words[2 + i], v, vt, vn, vertices)
            self.make_corner(words[3 + i], v, vt, vn, vertices)

    # Construct vertices based on corner description and vertex, texture, normal lists
    def make_corner(
            self, corner_description: str, 
            v: list[list[float]], 
            vt: list[list[float]], 
            vn: list[list[float]],
            vertices: list[float]) -> None:
        
        v_vt_vn = corner_description.split("/")
        for element in v[int(v_vt_vn[0])-1]:
            vertices.append(element)
        for element in vt[int(v_vt_vn[1])-1]:
            vertices.append(element)
        for element in vn[int(v_vt_vn[2])-1]:
            vertices.append(element)

    # Destroy VAO and VBO used by the CubeMesh
    def destroy(self):

        glDeleteVertexArrays(1, (self.vao,))
        glDeleteBuffers(1, (self.vbo,))

class Material:

    # Initialize the Material class by loading a texture from a file
    def __init__(self, filepath):
        
        # Generate a texture ID and bind it
        self.texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.texture)
         # Set texture parameters
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST_MIPMAP_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        
        # Load the image from the file and upload it as a texture
        with Image.open(filepath, mode = "r") as image:
            image_width, image_heigth = image.size
            image = image.convert("RGBA")
            image_data = bytes(image.tobytes())
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, image_width, image_heigth, 0, GL_RGBA, GL_UNSIGNED_BYTE, image_data)
        glGenerateMipmap(GL_TEXTURE_2D)
    
    # Bind the texture for use in rendering
    def use(self):

        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, self.texture)

    # Delete the texture
    def destroy(self):

        glDeleteTextures(1, (self.texture,))

if __name__ == "__main__":
    
    window = initialize_glfw()
    App(window)

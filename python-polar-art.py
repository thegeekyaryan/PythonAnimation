import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# Initialize figure with a dark, elegant background
fig, ax = plt.subplots(figsize=(8, 8), facecolor='#0b0f19')
ax.set_facecolor('#0b0f19')
ax.set_xlim(-1.8, 1.8)
ax.set_ylim(-1.8, 1.8)
ax.axis('off')

# High-resolution theta array for smooth curves
theta = np.linspace(0, 2 * np.pi, 1200)

# Create layered glowing lines for depth and sophistication
num_layers = 6
lines = [ax.plot([], [], lw=1.8, alpha=0.75)[0] for _ in range(num_layers)]

# Sophisticated neon gradient color palette
colors = ['#4f46e5', '#7c3aed', '#db2777', '#f43f5e', '#fb923c', '#38bdf8']
for line, color in zip(lines, colors):
    line.set_color(color)

def init():
    for line in lines:
        line.set_data([], [])
    return lines

def update(frame):
    # 400 total frames at 50ms per frame = exactly 20 seconds duration
    t = (frame / 400.0) * 2.0 * np.pi
    
    for i, line in enumerate(lines):
        # Evolving harmonic frequencies and phase shifts
        k = 4 + (i * 0.4) + np.sin(t * 0.5 + i) * 1.2
        r = np.sin(k * theta) * (1.0 + 0.25 * np.cos(t + i * 0.3))
        
        # Dynamic rotation and scaling
        angle_offset = t * (0.15 if i % 2 == 0 else -0.15) * (i + 1)
        x = r * np.cos(theta + angle_offset)
        y = r * np.sin(theta + angle_offset)
        
        line.set_data(x, y)
        
    return lines

# Configuration: 400 frames with a 50ms interval = 20,000ms (20 seconds)
anim = FuncAnimation(
    fig, 
    update, 
    init_func=init, 
    frames=400, 
    interval=50, 
    blit=True
)

# Optional: To save the animation as an MP4 or GIF, uncomment below:
# anim.save('elegant_animation.mp4', fps=20, writer='ffmpeg', dpi=200)

plt.tight_layout()
plt.show()

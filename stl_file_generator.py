import numpy as np
import os

class PipeSTLGenerator:
    """Generate STL files for OpenFOAM cylindrical pipe simulations"""

    def __init__(self, radius=0.05, length=1.0, n_segments=72):
        """
        Initialize pipe generator

        Parameters:
        -----------
        radius : float
            Pipe radius in meters (default: 0.05)
        length : float
            Pipe length in meters (default: 1.0)
        n_segments : int
            Number of segments around circumference (default: 72)
        """
        self.radius = radius
        self.length = length
        self.n_segments = n_segments

    def write_stl_header(self, f, name):
        """Write STL file header"""
        f.write(f"solid {name}\n")

    def write_stl_footer(self, f, name):
        """Write STL file footer"""
        f.write(f"endsolid {name}\n")

    def write_facet(self, f, normal, v1, v2, v3):
        """Write a single facet (triangle) to STL file with predefined normal"""
        f.write(f"  facet normal {normal[0]:.6f} {normal[1]:.6f} {normal[2]:.6f}\n")
        f.write("    outer loop\n")
        f.write(f"      vertex {v1[0]:.6f} {v1[1]:.6f} {v1[2]:.6f}\n")
        f.write(f"      vertex {v2[0]:.6f} {v2[1]:.6f} {v2[2]:.6f}\n")
        f.write(f"      vertex {v3[0]:.6f} {v3[1]:.6f} {v3[2]:.6f}\n")
        f.write("    endloop\n")
        f.write("  endfacet\n")

    def generate_circle_points(self, z, n_points=None):
        """Generate points on a circle at height z"""
        if n_points is None:
            n_points = self.n_segments

        angles = np.linspace(0, 2*np.pi, n_points, endpoint=False)
        x = self.radius * np.cos(angles)
        y = self.radius * np.sin(angles)
        z_arr = np.full(n_points, z)

        return np.column_stack([x, y, z_arr])

    def generate_inlet(self, filename="inlet.stl"):
        """Generate inlet face (circle at z=0) - normal points INTO pipe (negative z)"""
        with open(filename, 'w') as f:
            self.write_stl_header(f, "inlet")

            # Generate circle points
            points = self.generate_circle_points(0.0)
            center = np.array([0.0, 0.0, 0.0])

            # Create triangular fan from center - normal points in -z direction
            normal = np.array([0.0, 0.0, -1.0])  # Points INTO the pipe
            for i in range(self.n_segments):
                v1 = center
                v2 = points[i]
                v3 = points[(i + 1) % self.n_segments]
                self.write_facet(f, normal, v1, v2, v3)

            self.write_stl_footer(f, "inlet")
        print(f"Generated {filename}")

    def generate_outlet(self, filename="outlet.stl"):
        """Generate outlet face (circle at z=length) - normal points OUT of pipe (positive z)"""
        with open(filename, 'w') as f:
            self.write_stl_header(f, "outlet")

            # Generate circle points
            points = self.generate_circle_points(self.length)
            center = np.array([0.0, 0.0, self.length])

            # Create triangular fan from center - normal points in +z direction
            normal = np.array([0.0, 0.0, 1.0])  # Points OUT of the pipe
            for i in range(self.n_segments):
                v1 = center
                v2 = points[i]
                v3 = points[(i + 1) % self.n_segments]
                self.write_facet(f, normal, v1, v2, v3)

            self.write_stl_footer(f, "outlet")
        print(f"Generated {filename}")

    def generate_wall(self, filename="wall.stl"):
        """Generate cylindrical wall surface - normals point outward radially"""
        with open(filename, 'w') as f:
            self.write_stl_header(f, "wall")

            # Generate circles at both ends
            bottom_points = self.generate_circle_points(0.0)
            top_points = self.generate_circle_points(self.length)

            # Create rectangular patches between circles
            for i in range(self.n_segments):
                next_i = (i + 1) % self.n_segments

                # Calculate outward-pointing normal for this segment
                mid_angle = 2 * np.pi * (i + 0.5) / self.n_segments
                normal = np.array([np.cos(mid_angle), np.sin(mid_angle), 0.0])

                # Two triangles per rectangular patch
                # Triangle 1
                self.write_facet(f, normal, bottom_points[i], top_points[i], bottom_points[next_i])
                # Triangle 2
                self.write_facet(f, normal, top_points[i], top_points[next_i], bottom_points[next_i])

            self.write_stl_footer(f, "wall")
        print(f"Generated {filename}")

    def generate_pipe(self, filename="pipe.stl"):
        """Generate complete pipe with separate regions in one STL file"""
        with open(filename, 'w') as f:
            # INLET REGION
            f.write("solid inlet\n")
            bottom_points = self.generate_circle_points(0.0)
            center_bottom = np.array([0.0, 0.0, 0.0])
            inlet_normal = np.array([0.0, 0.0, -1.0])

            for i in range(self.n_segments):
                v1 = center_bottom
                v2 = bottom_points[i]
                v3 = bottom_points[(i + 1) % self.n_segments]
                self.write_facet(f, inlet_normal, v1, v2, v3)
            f.write("endsolid inlet\n")

            # OUTLET REGION
            f.write("solid outlet\n")
            top_points = self.generate_circle_points(self.length)
            center_top = np.array([0.0, 0.0, self.length])
            outlet_normal = np.array([0.0, 0.0, 1.0])

            for i in range(self.n_segments):
                v1 = center_top
                v2 = top_points[i]
                v3 = top_points[(i + 1) % self.n_segments]
                self.write_facet(f, outlet_normal, v1, v2, v3)
            f.write("endsolid outlet\n")

            # WALL REGION
            f.write("solid wall\n")
            for i in range(self.n_segments):
                next_i = (i + 1) % self.n_segments

                # Calculate outward-pointing normal for this segment
                mid_angle = 2 * np.pi * (i + 0.5) / self.n_segments
                wall_normal = np.array([np.cos(mid_angle), np.sin(mid_angle), 0.0])

                # Two triangles per rectangular patch
                self.write_facet(f, wall_normal, bottom_points[i], top_points[i], bottom_points[next_i])
                self.write_facet(f, wall_normal, top_points[i], top_points[next_i], bottom_points[next_i])
            f.write("endsolid wall\n")

        print(f"Generated {filename}")

    def generate_all(self, output_dir=".", prefix=""):
        """Generate all four STL files"""
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        files = {
            "inlet": f"{prefix}inlet.stl" if prefix else "inlet.stl",
            "outlet": f"{prefix}outlet.stl" if prefix else "outlet.stl",
            "wall": f"{prefix}wall.stl" if prefix else "wall.stl",
            "pipe": f"{prefix}pipe.stl" if prefix else "pipe.stl"
        }

        for key, fname in files.items():
            filepath = os.path.join(output_dir, fname)
            getattr(self, f"generate_{key}")(filepath)

        print(f"\nAll files generated successfully!")
        print(f"Radius: {self.radius} m")
        print(f"Length: {self.length} m")
        print(f"Segments: {self.n_segments}")


# Example usage
if __name__ == "__main__":
    generator = PipeSTLGenerator(radius=0.03, length=1.5, n_segments=72)
    generator.generate_all(output_dir="my_pipe")
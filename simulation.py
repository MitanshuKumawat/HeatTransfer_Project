import os
import shutil
import subprocess
import time

CASE_TEMPLATE_DIR = "CASE_TEMPLATE"

class SimulationManager:
    def __init__(self, template_dir=CASE_TEMPLATE_DIR):
        self.template_dir = template_dir

    def create_case_from_template(self, inputs, stl_path):
        """
        Create a new case directory from template and update parameters.
        """

        run_id = time.strftime("%Y%m%d-%H%M%S")
        case_dir = os.path.join("cases", f"case_{run_id}")
        if os.path.exists(case_dir):
            shutil.rmtree(case_dir)
        shutil.copytree(self.template_dir, case_dir)

        # Copy STL file
        geom_target = os.path.join(case_dir, "geometry.stl")
        shutil.copy(stl_path, geom_target)

        # Update controlDict
        self._update_control_dict(os.path.join(case_dir, "system", "controlDict"), inputs)

        # Update physicalProperties
        self._update_physical_properties(os.path.join(case_dir, "constant", "physicalProperties"), inputs)

        return case_dir

    def _update_control_dict(self, filepath, inputs):
        lines = []
        with open(filepath, "r") as f:
            for line in f:
                if line.strip().startswith("startTime"):
                    lines.append(f"startTime       {inputs['startTime']};\n")
                elif line.strip().startswith("endTime"):
                    lines.append(f"endTime         {inputs['endTime']};\n")
                elif line.strip().startswith("deltaT"):
                    lines.append(f"deltaT          {inputs['deltaT']};\n")
                else:
                    lines.append(line)
        with open(filepath, "w") as f:
            f.writelines(lines)

    def _update_physical_properties(self, filepath, inputs):
        lines = []
        with open(filepath, "r") as f:
            for line in f:
                if line.strip().startswith("mu "):
                    # keep unit dimensions, replace last value
                    parts = line.split()
                    parts[-1] = f"{inputs['mu']};"
                    lines.append(" ".join(parts) + "\n")
                elif line.strip().startswith("Pr "):
                    parts = line.split()
                    parts[-1] = f"{inputs['Pr']};"
                    lines.append(" ".join(parts) + "\n")
                else:
                    lines.append(line)
        with open(filepath, "w") as f:
            f.writelines(lines)

    def run_simulation(self, case_dir):
        """
        Run the solver with OpenFOAM sourced, capture logs.
        """
        env = os.environ.copy()
        bashrc = "/opt/openfoam12/etc/bashrc"

        command = f"bash -c 'source {bashrc} && cd {case_dir} && foamRun'"

        process = subprocess.Popen(
            command, shell=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            universal_newlines=True, executable="/bin/bash"
        )

        logs = ""
        for line in process.stdout:
            logs += line
        process.wait()

        return logs

"""
### FILE: app.py
Streamlit web app GUI for simulation input, STL upload, and results display.
"""
import streamlit as st
import os
from simulation import SimulationManager
from post_processing import post_process_wrapper

# Initialize simulation manager
sim_manager = SimulationManager()

st.set_page_config(page_title="OpenFOAM Runner", layout="wide")
st.title("OpenFOAM Runner")

st.sidebar.header("Simulation Parameters")

# Input fields
params = {}
params["mu"] = st.sidebar.text_input("Viscosity (mu)", "1e-3")
params["Pr"] = st.sidebar.text_input("Prandtl number (Pr)", "0.71")
params["startTime"] = st.sidebar.text_input("Start time", "0")
params["endTime"] = st.sidebar.text_input("End time", "10")
params["deltaT"] = st.sidebar.text_input("Time step (deltaT)", "0.001")

# File uploader for STL
st.sidebar.subheader("Geometry (.stl)")
stl_file = st.sidebar.file_uploader("Upload STL file", type=["stl"])

# Run button
if st.sidebar.button("RUN SIMULATION"):
    if not stl_file:
        st.error("Please upload a .stl geometry file")
    else:
        with st.spinner("Setting up case and running simulation..."):
            # Save STL to a temp path
            stl_tmp_path = os.path.join("/tmp", stl_file.name)
            with open(stl_tmp_path, "wb") as f:
                f.write(stl_file.read())

            try:
                # Create case
                case_dir = sim_manager.create_case_from_template(params, stl_tmp_path)
                st.success(f"Case created at {case_dir}")

                # Run solver and capture logs
                logs = sim_manager.run_simulation(case_dir)
                st.text_area("Solver Logs", logs, height=400)

                # Post process
                assets_dir = post_process_wrapper(case_dir)
                st.success("Post-processing complete. Results ready.")

                # Display up to 4 results
                st.subheader("Results")
                imgs = []
                for f in os.listdir(assets_dir):
                    if f.lower().endswith((".png", ".jpg", ".jpeg", ".gif")):
                        imgs.append(os.path.join(assets_dir, f))

                cols = st.columns(2)
                for i in range(4):
                    if i < len(imgs):
                        cols[i % 2].image(imgs[i], caption=os.path.basename(imgs[i]))
                    else:
                        cols[i % 2].info("(not generated)")

            except Exception as e:
                st.error(f"Error: {e}")

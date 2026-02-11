try:
    print("Script is starting...")

    # Imports
    import pandas as pd
    import matplotlib.pyplot as plt
    import numpy as np
    import os
    from pathlib import Path

    # ===============================
    # 1️⃣ Define folders
    # ===============================
    source_folder = r"G:\My Drive\Desy_Project\Stress Strain Data"
    target_folder = r"G:\My Drive\Desy_Project\Abstract"

    # Create target folder if it doesn't exist
    Path(target_folder).mkdir(exist_ok=True)
    print("Target folder ready:", target_folder)

    # ===============================
    # 2️⃣ Change working directory to target folder
    # ===============================
    os.chdir(target_folder)
    print("Changed working directory to:", os.getcwd())

    # ===============================
    # 3️⃣ Load specimen dimensions CSV
    # ===============================
    specimen_csv = os.path.join(source_folder, "Specimen dimensions as csv.csv")
    if not os.path.exists(specimen_csv):
        raise FileNotFoundError(f"CSV file not found: {specimen_csv}")

    specimen_sizes = pd.read_csv(specimen_csv, header=0)
    names = specimen_sizes["filename"]
    thick = specimen_sizes["thickness"]
    wide = specimen_sizes["width"]
    print("CSV loaded successfully.")

    # ===============================
    # 4️⃣ Loop through log files in source folder
    # ===============================
    for f in os.listdir(source_folder):
        full_path = os.path.join(source_folder, f)

        # Only process valid .log files
        if f.endswith('.log') and os.stat(full_path).st_size > 1000 and ("Al6" in f and "1150" in f):
            log = pd.read_csv(full_path, sep="\s+", header=2)

            # Extract columns
            time_data = log["time"]
            load = log["loadcell"]
            displacement = log["crosshead"]
            beamstop = log["beamstop"]

            # ===============================
            # 5️⃣ Find specimen dimensions
            # ===============================
            thickness = None
            width = None
            for line_no, fields in enumerate(names):
                if f[:-6] in fields:
                    if pd.notna(thick[line_no]):
                        thickness = thick[line_no]
                        width = wide[line_no]
                        break
                    else:
                        width = 8
                        thickness = 1

            if thickness is None or width is None:
                print(f"Warning: Dimensions not found for {f}, using defaults.")
                width = 8
                thickness = 1

            # ===============================
            # 6️⃣ Calculate stress and strain
            # ===============================
            fullmacrostrain_corr = []
            E_Mod = 190000  # Young's modulus in MPa (190 GPa)
            fullmacrostrain = 100 * (displacement - displacement[0]) / 8000

            if load.iloc[-1] < -5.7:
                fullmacrostress = 1000 * (load - load.iloc[-1]) / (width * thickness)
            else:
                fullmacrostress = 1000 * (load + 5.9595) / (width * thickness)

            # Correction factor
            sigma_1 = 100
            sigma_2 = 250
            sigma_1_index = fullmacrostress.sub(sigma_1).abs().lt(1).idxmax()
            sigma_2_index = fullmacrostress.sub(sigma_2).abs().lt(1).idxmax()
            factor = ((fullmacrostrain[sigma_2_index] - fullmacrostrain[sigma_1_index]) - 
                      ((sigma_2 - sigma_1) * 100 / E_Mod)) / (sigma_2 - sigma_1)

            for i in np.arange(len(fullmacrostress)):
                if i <= sigma_1_index:
                    fullmacrostrain_corr.append(100 * fullmacrostress[i] / E_Mod)
                else:
                    fullmacrostrain_corr.append(
                        fullmacrostrain_corr[sigma_1_index] +
                        fullmacrostrain[i] - fullmacrostrain[sigma_1_index] -
                        ((fullmacrostress[i] - fullmacrostress[sigma_1_index]) * factor)
                    )

            # ===============================
            # 7️⃣ Plot stress-strain curve
            # ===============================
            plt.plot(
                fullmacrostrain, fullmacrostress,
                label=f"{f[:-6]}, {width} mmw, {thickness} mmt",
                linewidth=2
            )
            plt.grid(which='major', axis='both', color='k', linestyle='--', alpha=0.3)
            plt.legend(loc="upper right", fontsize=8, ncol=2)
            plt.pause(0.5)

    # ===============================
    # 8️⃣ Finalize plot
    # ===============================
    plt.xlabel("Strain (%)")
    plt.ylabel("Stress (MPa)")
    plt.title("Stress-Strain Curves")
    plt.grid(which='major', axis='both', color='k', linestyle='--', alpha=0.3)
    plt.legend(loc="upper right")
    plt.show()

except Exception as e:
    import traceback
    print("ERROR:", e)
    traceback.print_exc()

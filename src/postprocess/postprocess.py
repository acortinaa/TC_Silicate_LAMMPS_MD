from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import scienceplots
from matplotlib.ticker import ScalarFormatter
from matplotlib import ticker

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIR = PROJECT_ROOT / "src"
path_figures = PROJECT_ROOT / "mem_tex" / "figures"

plt.style.use(['science', 'ieee'])
plt.rcParams.update({
    "font.size": 14,
    "legend.fontsize": 14,
    "xtick.labelsize": 14,
    "ytick.labelsize": 14,
    "legend.fancybox": False,

})

def extract_data_from_log(filename):
    """
    Extracts data from LAMMPS log.
    """
    all_dfs = []
    current_headers = None
    current_rows = []

    with open(filename, 'r') as f:
        for line in f:
            line = line.replace(',', ' ')
            parts = line.strip().split()
            if not parts: continue

            # If line starts with Step, new header
            if parts[0].lower() == 'step':
                if current_headers and current_rows:
                    all_dfs.append(pd.DataFrame(current_rows, columns=current_headers))
                
                current_headers = parts
                current_rows = []
                continue

            try:
                float(parts[0])
                if current_headers and len(parts) == len(current_headers):
                    current_rows.append(parts)
            except ValueError:
                continue

        # Appends last processed block
        if current_headers and current_rows:
            all_dfs.append(pd.DataFrame(current_rows, columns=current_headers))

    if not all_dfs:
        print("Error:\tData not found.")
        return None

    df = pd.concat(all_dfs, axis=0, ignore_index=True)
    df = df.apply(pd.to_numeric, errors='coerce')
    df = df.drop_duplicates(subset=['Step'], keep='last').sort_values('Step')

    print(f"\n[1/3] Log data uploaded: {len(df)} pasos totales encontrados.")
    return df

def graph_thermodynamics(df):
    fig, (ax1, ax2) = plt.subplots(
        2, 1,
        figsize=(6, 6),
        sharex=True
    )
    fig.align_ylabels(axs=[ax1,ax2])

    ax1.plot(
        df['Step'],
        df['Temp'],
        color='tab:red',
        lw=1.0
    )

    ax1.set_ylabel('Temperature (K)')

    ax1.grid(
        True,
        alpha=0.4,
        ls='--'
    )

    ax1.set_title(
        r'Thermal and Energetic Stabilization ($SiO_2$)',
        pad=15
    )

    # ---------------- Energy ----------------

    ax2.plot(
        df['Step'],
        df['TotEng'],
        color='tab:blue',
        lw=1.0
    )

    ax2.set_xlabel('Simulation step')

    ax2.set_ylabel(
        'Total Energy (kcal/mol)'
    )

    ax2.grid(
        True,
        alpha=0.4,
        ls='--'
    )

    # Scientific notation
    ax2.xaxis.set_major_formatter(
        ScalarFormatter(useMathText=True)
    )

    ax2.ticklabel_format(
        style='sci',
        axis='x',
        scilimits=(0,0)
    )

    ax2.yaxis.set_major_formatter(
        ScalarFormatter(useMathText=True)
    )

    ax2.ticklabel_format(
        style='sci',
        axis='y',
        scilimits=(0,0)
    )

    plt.tight_layout()

    plt.savefig(
        path_figures / "thermo_stabilization.pdf",
        bbox_inches='tight'
    )

    print("[2/3] Thermodynamic graph completed.")

def graph_rdf(filename):
    print(f"[3/3] Processing RDF from {filename}...")
    try:
        blocks = []
        current_block = []

        with open(filename, 'r') as f:
            for line in f:
                if line.startswith('#'): continue
                parts = line.split()
                if len(parts) == 2:
                    if current_block: blocks.append(current_block)
                    current_block = []
                    continue
                if len(parts) > 2:
                    current_block.append(parts)
            if current_block: blocks.append(current_block)

        if not blocks:
            print("Error: RDF file empty")
            return

        df_rdf = pd.DataFrame(blocks[-1]).apply(pd.to_numeric)

        r = df_rdf.iloc[:, 1]
        g_sio = df_rdf.iloc[:, 2]
        g_oo = df_rdf.iloc[:, 4]
        g_sisi = df_rdf.iloc[:, 6]

        fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(4, 6), sharex=True)
        for ax in [ax1, ax2, ax3]:
            ax.xaxis.set_major_locator(ticker.MultipleLocator(1.0))
            ax.xaxis.set_minor_locator(ticker.MultipleLocator(0.5))
            ax.tick_params(axis='x', which='major', length=6)
            ax.tick_params(axis='x', which='minor', length=3)

        ax1.plot(r, g_sio, color='tab:red', lw=1.0)
        ax1.axvline(x=1.61, color='k', ls='--', lw=0.8, alpha=0.5, label=r'1.61 $\text{\AA}$')
        ax1.set_ylabel(r'$g_{Si-O}(r)$')
        ax1.legend(loc='upper right', frameon=True, fontsize='medium', fancybox=False, facecolor="white", edgecolor="black", framealpha=1)

        ax2.plot(r, g_oo, color='tab:blue', lw=1.0)
        ax2.axvline(x=2.63, color='k', ls='--', lw=0.8, alpha=0.5, label=r'2.63 $\text{\AA}$')
        ax2.set_ylabel(r'$g_{O-O}(r)$')
        ax2.legend(loc='upper right', frameon=True, fontsize='medium', fancybox=False, facecolor="white", edgecolor="black", framealpha=1)

        ax3.plot(r, g_sisi, color='tab:green', lw=1.0)
        ax3.axvline(x=3.08, color='k', ls='--', lw=0.8, alpha=0.5, label=r'3.08 $\text{\AA}$')
        ax3.set_ylabel(r'$g_{Si-Si}(r)$')
        ax3.set_xlabel(r'$r$ ($\text{\AA}$)')
        ax3.legend(loc='upper right', frameon=True, fontsize='medium', fancybox=False, facecolor="white", edgecolor="black", framealpha=1)

        for ax in [ax1, ax2, ax3]:
            ax.set_xlim(0, 8)
            ax.set_ylim(0, None)
            ax.grid(True, alpha=0.3, ls=':')

        plt.tight_layout()
        plt.savefig(path_figures / "rdf_subplots.png", dpi=300, bbox_inches='tight')

    except Exception as e:
        print(f"Error processing RDF: {e}")


class ReverseNEMDProcessor:
    def __init__(self):
        self.results = []

    def extract_swap_data(self, log_file):
        """
        Automatically extracts exchanged energy and actual steps from LAMMPS log.
        Returns: (delta_energy_kcal, delta_steps)
        """
        steps = []
        energies = []

        with open(log_file, 'r') as f:
            for line in f:
                parts = line.split()
                if len(parts) < 2: continue
                try:
                    step = int(parts[0])
                    # Assuming f_MP is the last column in thermo_style
                    val = float(parts[-1])
                    if val != 0:
                        steps.append(step)
                        energies.append(val)
                except (ValueError, IndexError):
                    continue

        if len(steps) < 10:
            raise ValueError(f"Insufficient f_MP data in {log_file}")

        # Discard the first 20% of the log data to ensure steady-state
        cut = int(0.2 * len(steps))
        delta_e = abs(energies[-1] - energies[cut])
        delta_s = steps[-1] - steps[cut]
        
        return delta_e, delta_s

    def calculate_k(self, temp_profile_file, log_file, param_unit_cell=7.12, L33n=8, timestep_fs=0.776, T_nominal=300):
        """
        Calculates thermal conductivity using Fourier's Law and rNEMD data.
        """
        thickness = L33n * param_unit_cell
        area = (3 * param_unit_cell)**2 # Cross-section Lx * Ly

        blocks = []
        current_block = []

        with open(temp_profile_file, 'r') as f:
            for line in f:
                if line.startswith('#'):
                    continue

                parts = line.split()

                if len(parts) == 3:
                    if current_block:
                        blocks.append(current_block)

                    current_block = []

                elif len(parts) >= 4:
                    current_block.append([
                        float(parts[1]),
                        float(parts[3])
                    ]) # z, temp

        if current_block:
            blocks.append(current_block)

        # Process the final averaged block
        if len(blocks) == 0:
            print(f"[ERROR] Empty temp profile: {temp_profile_file}")
            return None

        # DEBUG / plotting dataframe using final averaged block
        df = pd.DataFrame(blocks[-1], columns=['z', 'temp'])

        df['z'] *= thickness # Convert reduced to Angstroms
        df = df.sort_values('z').reset_index(drop=True)

        ax = df.plot(
            x='z',
            y='temp',
            kind='scatter',
            title="Final averaged block DEBUG"
        )

        fig = ax.get_figure()

        fig.savefig(
            path_figures / f"plot_debug_{L33n}.png",
            dpi=200
        )

        if L33n == 8:

            fig, ax = plt.subplots(figsize=(6,4))

            ax.scatter(
                df["z"] * 0.1,
                df["temp"],
                s=20,
                alpha=0.8,
                label="Temperature profile"
            )

            ax.set_xlabel("z (nm)", fontsize=12)
            ax.set_ylabel("Temperature (K)", fontsize=12)

            ax.set_title(
                rf"rNEMD Temperature Profile: "
                rf"$3\times3\times{L33n}$ cell "
                rf"($L={thickness*0.1:.1f}\ nm$)",
                fontsize=14
            )

            ax.grid(True, linestyle="--", alpha=0.4)

            fig.savefig(
                path_figures / "temperature_profile_L8.pdf",
                dpi=300,
                bbox_inches="tight"
            )

            plt.close(fig)

        try:
            swap_e_kcal, actual_steps = self.extract_swap_data(log_file)

        except Exception as e:
            print(f"Error: {e}")
            return None

        kcalmol_to_J = 4184.0 / 6.02214076e23

        total_time_s = actual_steps * timestep_fs * 1e-15

        area_m2 = area * 1e-20

        # Flux J = Energy / (2 * Area * Time) -> Factor 2 for periodicity
        heat_flux = (
            swap_e_kcal * kcalmol_to_J
        ) / (
            2.0 * area_m2 * total_time_s
        )

        k_values = []

        for block in blocks:
            df_block = pd.DataFrame(
                block,
                columns=['z', 'temp']
            )

            df_block['z'] *= thickness # Convert reduced to Angstroms

            df_block = df_block.sort_values('z').reset_index(drop=True)

            # Fit regions:
            n = len(df_block)
            cut1_left = 0.10
            cut2_left = 0.50
            cut1_right = 0.55
            cut2_right = 0.95
            # print(f"cut1_left:\t{cut1_left}")
            # print(f"cut2_left:\t{cut2_left}")
            # print(f"cut1_right:\t{cut1_right}")
            # print(f"cut2_right:\t{cut2_right}")

            left_start  = int(cut1_left * n)
            left_end    = int(cut2_left * n)

            right_start = int(cut1_right * n)
            right_end   = int(cut2_right * n)

            left_region = df_block.iloc[left_start:left_end]

            right_region = df_block.iloc[right_start:right_end]

            coef_l = np.polyfit(
                left_region['z'],
                left_region['temp'],
                1
            )

            coef_r = np.polyfit(
                right_region['z'],
                right_region['temp'],
                1
            )

            # Physical gradient is the average of absolute slopes
            avg_gradient_K_A = 0.5 * (
                abs(coef_l[0]) + abs(coef_r[0])
            )

            grad_K_m = avg_gradient_K_A * 1e10 # K/A to K/m

            kappa_i = heat_flux / grad_K_m

            k_values.append(kappa_i)

        kappa = np.mean(k_values)

        # Standard error of the mean
        k_err = np.std(k_values, ddof=1) / np.sqrt(len(k_values))

        self.results.append({
            'thickness': thickness,
            'temperature': T_nominal,
            'k': kappa,
            'k_err': k_err
        })

        print(f"--- rNEMD REPORT ({T_nominal}K, L={thickness:.1f}A) ---")

        print(
            f"Steps: {actual_steps} | "
            f"Grad: {avg_gradient_K_A:.4f} K/A | "
            f"k: {kappa:.4f} +/- {k_err:.4f} W/mK"
        )

        self.plot_temperature_profile(
            (
                coef_l,
                coef_r,
                left_region,
                right_region,
                df
            ),
            thickness,
            T_nominal,
            L33n
        )

        return kappa

    def plot_temperature_profile(self, plot_data, thickness, temperature, L33n=None):
        """Generates diagnostic plot of the V-shape profile and linear fits."""

        c_l, c_r, reg_l, reg_r, df_all = plot_data

        # Convert Å -> nm
        df_all = df_all.copy()
        reg_l = reg_l.copy()
        reg_r = reg_r.copy()

        df_all['z'] *= 0.1
        reg_l['z'] *= 0.1
        reg_r['z'] *= 0.1

        plt.figure(figsize=(6,4))

        plt.plot(df_all['z'], df_all['temp'], 'o', ms=4,
                color='lightgray', label='Non-linear/Raw')

        plt.plot(reg_l['z'], reg_l['temp'], 's', ms=4,
                color='tab:blue', label='Left Fit')

        plt.plot(reg_r['z'], reg_r['temp'], '^', ms=4,
                color='tab:orange', label='Right Fit')

        # Draw fit lines
        for c, reg, col in [
            (c_l, reg_l, 'tab:blue'),
            (c_r, reg_r, 'tab:orange')
        ]:
            z = np.linspace(reg['z'].min(), reg['z'].max(), 50)

            slope_nm = c[0] * 10.0

            plt.plot(
                z,
                slope_nm * z + c[1],
                '-',
                color=col,
                lw=2
            )

        plt.xlabel(r'$z$ (nm)')
        plt.ylabel('Temperature (K)')

        plt.legend(loc='upper right', frameon=True, fontsize='small', fancybox=False, facecolor="white", edgecolor="black", framealpha=1)
        plt.grid(alpha=0.3)

        plt.title(
            rf"rNEMD Temperature Profile: "
            rf"$3\times3\times{L33n}$ cell "
            rf"($L={thickness*0.1:.1f}\ \mathrm{{nm}}$)",
            fontsize=14
        )

        plt.savefig(
            path_figures / f"profile_{temperature}K_{int(thickness)}A.pdf",
            dpi=300,
            bbox_inches="tight"
        )

        plt.close()

    def plot_comparison(self):
        """
        Plot thermal conductivity vs system thickness.
        """
        if not self.results:
            return

        df = pd.DataFrame(self.results)

        # ordenar por tamaño
        df = df.sort_values('thickness')

        fig, ax = plt.subplots(figsize=(6,4))

        ax.errorbar(
            df['thickness'] * 0.1,
            df['k'],
            yerr=df['k_err'],
            fmt='s-.',
            lw=0.8,
            ms=5,
            capsize=4
        )

        ax.set_xlabel(r'Thickness ($\mathrm{nm}$)')
        ax.set_ylabel(r'$k$ (W/mK)')

        ax.grid(True, ls='--', alpha=0.4)

        # plt.title(
        #     'Thermal Conductivity vs System Size',
        #     pad=15
        # )

        ax.tick_params(axis='x', pad=6)
        ax.tick_params(axis='y', pad=6)

        ax.xaxis.labelpad = 10
        ax.yaxis.labelpad = 10

        plt.tight_layout()

        plt.savefig(
            path_figures / "rnemd_k_vs_thickness.pdf",
            bbox_inches='tight'
        )

        print("[rNEMD] Thickness comparison plot completed.")

    def plot_bulk_extrapolation(self):
        if len(self.results) < 2:
            return

        df = pd.DataFrame(self.results)

        df = df.sort_values("thickness")

        x = (10 / df["thickness"].values) # to nm
        y = 1.0 / df["k"].values

        # Error propagation:
        # y = 1/k -> dy = dk / k²
        yerr = df["k_err"].values / (df["k"].values ** 2)

        # Weighted linear regression
        weights = 1.0 / yerr

        coef, cov = np.polyfit(
            x,
            y,
            1,
            w=weights,
            cov=True
        )

        slope, intercept = coef

        slope_err = np.sqrt(cov[0, 0])
        intercept_err = np.sqrt(cov[1, 1])

        k_bulk = 1.0 / intercept

        k_bulk_err = intercept_err / (intercept ** 2)

        print("\n--- BULK EXTRAPOLATION ---")

        print(
            f"k_bulk = {k_bulk:.4f} +/- "
            f"{k_bulk_err:.4f} W/mK"
        )

        print(
            f"Fit: 1/k = "
            f"({slope:.4e} +/- {slope_err:.4e}) "
            f"(1/L) + "
            f"({intercept:.4e} +/- {intercept_err:.4e})"
        )

        lambda_eff = slope / (2.0 * intercept)

        lambda_err = lambda_eff * np.sqrt(
            (slope_err / slope)**2 + 
                (intercept_err / intercept)**2
        )

        print(f"lambda = {lambda_eff:.4f} +/- {lambda_err:.4f} nm")

        fig, ax = plt.subplots(figsize=(6,4))

        ax.errorbar(
            x,
            y,
            yerr=yerr,
            fmt='s',
            lw=0.8,
            ms=5,
            capsize=4,
            label='Simulation'
        )

        xx = np.linspace(0, x.max()*1.05, 200)

        yy = slope * xx + intercept

        ax.plot(
            xx,
            yy,
            '-',
            lw=1.5,
            label='Weighted fit'
        )

        text = (
            rf"$k_{{\infty}} = "
            rf"{k_bulk:.2f}"
            rf"\pm"
            rf"{k_bulk_err:.2f}"
            rf"\ \mathrm{{W/mK}}$"
        )

        ax.text(
            0.05,
            0.95,
            text,
            transform=ax.transAxes,
            va='top',
            bbox=dict(
                facecolor='white',
                edgecolor='black'
            )
        )

        ax.set_xlabel(r"$1/L$ ($\mathrm{nm}^{-1}$)")
        ax.set_ylabel(r"$1/k$ (mK/W)")

        ax.tick_params(axis='x', pad=6)
        ax.tick_params(axis='y', pad=6)

        ax.xaxis.labelpad = 10
        ax.yaxis.labelpad = 10

        ax.set_xlim(left=0)

        ax.grid(True, ls='--', alpha=0.4)

        ax.legend(loc='lower right', frameon=True, fontsize='small', fancybox=False, facecolor="white", edgecolor="black", framealpha=1)

        plt.tight_layout()

        plt.savefig(
            path_figures / "bulk_extrapolation.pdf",
            dpi=300,
            bbox_inches='tight'
        )

        plt.close()
# --- Execution ---
def main(project_root=None):
    global path_figures

    root = Path(project_root) if project_root is not None else PROJECT_ROOT
    source_dir = root / "src"
    path_figures = root / "mem_tex" / "figures"

    df_thermo = extract_data_from_log(source_dir / "run_338_300" / "log.lammps")
    # df_thermo = None

    if df_thermo is not None:
        df_thermo.to_csv(source_dir / "postprocess" / "data_extracted.csv", index=False)

        temp_max = df_thermo['Temp'].max()
        threshold_temp = 0.9 * temp_max
        # threshold_temp = 200

        try:
            step_threshold = df_thermo[df_thermo['Temp'] >= threshold_temp]['Step'].iloc[0]
            print(f"Dynamic Filter: T_max = {temp_max:.2f} K. Starting at Step {step_threshold} (90% T_max)")
        except IndexError:
            step_threshold = 200000

        df_plot = df_thermo[df_thermo['Step'] >= step_threshold]

        if not df_plot.empty:
            graph_thermodynamics(df_plot)
            # graph_thermodynamics(df_thermo)
        else:
            print("Warning: Step filter resulted in an empty DataFrame.")

        graph_rdf(source_dir / "lmmps_scripts" / "silica_rdf.dat")

    # Initialize class
    rnemd = ReverseNEMDProcessor()

    param_unit_cell = 7.12

    # Select relative paths
    runs = [
        # (source_dir / "run_332_300", 2, 300),
        (source_dir / "run_334_300", 4, 300),
        (source_dir / "run_336_300", 6, 300),
        (source_dir / "run_338_300", 8, 300),
        (source_dir / "run_3310_300", 10, 300),
        (source_dir / "run_3312_300", 12, 300),
        # (source_dir / "run_3314_300", 14, 300),
        # (source_dir / "run_3316_300", 16, 300),
    ]

    for run_path, L33n, temperature in runs:

        temp_file = run_path / "temp_profile.dat"
        log_file = run_path / "log.lammps"

        # Skip unfinished simulations
        if not temp_file.exists():
            print(f"[WARNING] Missing file: {temp_file}")
            continue

        print(f"\nProcessing {run_path}")

        rnemd.calculate_k(
            temp_profile_file=temp_file,
            log_file=log_file,
            param_unit_cell=param_unit_cell,
            L33n=L33n,
            timestep_fs=0.766,
            T_nominal=temperature
        )

    rnemd.plot_comparison()
    rnemd.plot_bulk_extrapolation()


if __name__ == "__main__":
    main()

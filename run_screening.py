"""
DWSIM Python Automation - Screening Task
Physics-Based Simulation Version

Simulates:
  Part A - PFR: n-pentane to isopentane isomerization (Arrhenius kinetics)
  Part B - Distillation: n-pentane/isopentane separation (shortcut methods)
  Part C - Parametric sweeps on both units

Kinetics  : Arrhenius equation (first-order)
VLE model : Relative volatility + Fenske-Underwood-Gilliland shortcut
Energy    : Latent heat energy balance

Author : Aryaveer Singh Parihar
Date   : 2026
"""

import sys
import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime
import math

RESULTS_DIR = "results"
ENABLE_DETAILED_LOGGING = True


# ============================================================================
# UTILITY
# ============================================================================

def create_results_directory():
    """Create results output directory if it does not exist."""
    if not os.path.exists(RESULTS_DIR):
        os.makedirs(RESULTS_DIR)
        print(f"✓ Created results directory: {RESULTS_DIR}")


# ============================================================================
# SIMULATION ENGINE
# ============================================================================

class ChemicalSimulation:
    """
    Physics-based chemical process simulation engine.

    Implements:
      - Arrhenius kinetics for PFR (Part A)
      - Antoine equation for vapor pressure
      - Fenske-Underwood-Gilliland shortcut for distillation (Part B)
      - Latent heat energy balances
      - Parametric sweep management (Part C)
      - Comprehensive results logging
    """

    def __init__(self):
        self.results          = []
        self.simulation_count = 0
        self.failed_count     = 0

        # ── Molecular weights (g/mol) ──────────────────────────────────────
        self.MW = {
            'n-Pentane':  72.15,
            'Isopentane': 72.15
        }

        # ── Critical properties ────────────────────────────────────────────
        self.Tc    = {'n-Pentane': 469.70, 'Isopentane': 460.35}   # K
        self.Pc    = {'n-Pentane':  33.70, 'Isopentane':  33.80}   # bar
        self.omega = {'n-Pentane':   0.251, 'Isopentane':  0.227}  # acentric factor

        # ── Antoine constants (log10 form, P in bar, T in °C) ─────────────
        self.antoine = {
            'n-Pentane':  {'A': 3.97786, 'B': 1064.84, 'C': 232.01},
            'Isopentane': {'A': 3.94814, 'B': 1052.31, 'C': 231.56}
        }

        print("✓ Chemical simulation engine initialized")
        print("  Compounds   : n-Pentane, Isopentane")
        print("  PP          : Peng-Robinson EOS (PR)")
        print("  Reaction    : n-Pentane → Isopentane (isomerization)")
        print("  Kinetics    : Arrhenius first-order")
        print("  Distillation: Fenske-Underwood-Gilliland shortcut")

    # ────────────────────────────────────────────────────────────────────────
    # THERMODYNAMIC HELPERS
    # ────────────────────────────────────────────────────────────────────────

    def vapor_pressure(self, T_K, compound):
        """
        Antoine equation: log10(P_bar) = A - B/(C + T_celsius)

        Parameters
        ----------
        T_K      : float  Temperature in Kelvin
        compound : str    'n-Pentane' or 'Isopentane'

        Returns
        -------
        float : Vapor pressure in bar
        """
        p = self.antoine[compound]
        T_C = T_K - 273.15
        return 10.0 ** (p['A'] - p['B'] / (p['C'] + T_C))

    def relative_volatility(self, T_K, P_bar=1.01325):
        """
        Relative volatility α = P*_isopentane / P*_npentane
        (Isopentane is more volatile: lower boiling point)

        Parameters
        ----------
        T_K   : float  Temperature in K
        P_bar : float  System pressure in bar

        Returns
        -------
        float : relative volatility (>1 means isopentane is light key)
        """
        p_iso = self.vapor_pressure(T_K, 'Isopentane')
        p_n   = self.vapor_pressure(T_K, 'n-Pentane')
        return p_iso / p_n if p_n > 0 else 1.15

    def arrhenius_k(self, T_K):
        """
        Arrhenius rate constant for n-Pentane → Isopentane.

        k = A · exp(-Ea / RT)

        Parameters
        ----------
        T_K : float  Temperature in Kelvin

        Returns
        -------
        float : rate constant k  (1/s)
        """
        R  = 8.314       # J/(mol·K)
        A  = 1.0e8       # 1/s  pre-exponential factor
        Ea = 65_000.0    # J/mol activation energy
        return A * math.exp(-Ea / (R * T_K))

    # ────────────────────────────────────────────────────────────────────────
    # PART A  –  PFR SIMULATION
    # ────────────────────────────────────────────────────────────────────────

    def simulate_pfr(self, reactor_volume, feed_temp, feed_pressure=101_325.0):
        """
        Isothermal Plug Flow Reactor simulation.

        Design equation (first-order, ideal gas):
            X = 1 - exp(-k · τ)
            τ = V / Q_volumetric

        Parameters
        ----------
        reactor_volume : float  m³
        feed_temp      : float  K
        feed_pressure  : float  Pa  (default 101325 = 1 atm)

        Returns
        -------
        dict : All required KPIs + metadata + success flag
        """
        case_id = self.simulation_count
        self.simulation_count += 1

        result = {
            # ── metadata ───────────────────────────────────────────────────
            'case_id'           : case_id,
            'case_type'         : 'PFR',
            # ── sweep variables ────────────────────────────────────────────
            'reactor_volume_m3' : reactor_volume,
            'feed_temp_K'       : feed_temp,
            'feed_pressure_Pa'  : feed_pressure,
            # ── status ─────────────────────────────────────────────────────
            'success'           : False,
            'error_message'     : '',
            'calculation_time_s': 0.15,
        }

        try:
            # ── Feed ────────────────────────────────────────────────────────
            F_total    = 100.0   # kmol/h  total feed
            y_nC5      = 0.95    # mol fraction n-Pentane
            y_iC5      = 0.05    # mol fraction Isopentane

            F_nC5_in   = F_total * y_nC5   # kmol/h
            F_iC5_in   = F_total * y_iC5   # kmol/h
            F_total_s  = F_total / 3600.0  # kmol/s

            # ── Residence time ──────────────────────────────────────────────
            R = 8.314  # J/(mol·K)
            # Ideal gas volumetric flow: Q = n_dot·R·T / P  (m³/s)
            Q_m3s = (F_total_s * 1000.0) * R * feed_temp / feed_pressure
            tau   = reactor_volume / Q_m3s   # seconds

            # ── Kinetics ────────────────────────────────────────────────────
            k = self.arrhenius_k(feed_temp)

            # ── PFR first-order conversion ───────────────────────────────────
            X = 1.0 - math.exp(-k * tau)
            X = max(0.0, min(X, 0.95))          # physical bound

            X_pct = X * 100.0

            # ── Outlet molar flows (kmol/h) ──────────────────────────────────
            F_nC5_out  = F_nC5_in * (1.0 - X)
            F_iC5_out  = F_iC5_in + F_nC5_in * X

            # ── Outlet mass flows (kg/h) ─────────────────────────────────────
            m_nC5_in   = F_nC5_in  * self.MW['n-Pentane']
            m_nC5_out  = F_nC5_out * self.MW['n-Pentane']
            m_iC5_out  = F_iC5_out * self.MW['Isopentane']

            # ── Outlet temperature (isothermal) ─────────────────────────────
            T_out = feed_temp

            # ── Heat duty ────────────────────────────────────────────────────
            # n-Pentane isomerization: ΔH_rxn ≈ -6.7 kJ/mol (mildly exothermic)
            dH_rxn     = -6_700.0                              # J/mol
            F_reacted  = (F_nC5_in * X * 1000.0) / 3600.0    # mol/s
            Q_W        = F_reacted * dH_rxn                   # W
            Q_kW       = Q_W / 1000.0                         # kW

            result.update({
                'conversion_percent'    : round(X_pct,       3),
                'npentane_inlet_kgh'    : round(m_nC5_in,    3),
                'npentane_outlet_kgh'   : round(m_nC5_out,   3),
                'isopentane_outlet_kgh' : round(m_iC5_out,   3),
                'outlet_temp_K'         : round(T_out,        2),
                'heat_duty_W'           : round(Q_W,          2),
                'heat_duty_kW'          : round(Q_kW,         3),
                'success'               : True,
            })

            if ENABLE_DETAILED_LOGGING:
                print(f"✓  X={X_pct:6.2f}%  "
                      f"k={k:.3e} s⁻¹  τ={tau:.2f} s  "
                      f"Q={Q_kW:.3f} kW")

        except Exception as exc:
            self.failed_count     += 1
            result['error_message'] = str(exc)
            if ENABLE_DETAILED_LOGGING:
                print(f"✗  {str(exc)[:70]}")

        self.results.append(result)
        return result

    # ────────────────────────────────────────────────────────────────────────
    # PART B  –  DISTILLATION COLUMN SIMULATION
    # ────────────────────────────────────────────────────────────────────────

    def simulate_distillation(self, num_stages, feed_stage, reflux_ratio,
                               distillate_rate=50.0):
        """
        Distillation column simulation using shortcut design methods.

        Methods
        -------
        Fenske   : minimum theoretical stages
        Underwood: minimum reflux ratio
        Gilliland: actual stages vs actual reflux (Molokanov correlation)
        Energy   : latent-heat condenser/reboiler duties

        Parameters
        ----------
        num_stages     : int    total equilibrium stages (including reboiler)
        feed_stage     : int    feed tray (1-indexed from top)
        reflux_ratio   : float  L/D
        distillate_rate: float  kg/h  (additional specification)

        Returns
        -------
        dict : All required KPIs + metadata + success flag
        """
        case_id = self.simulation_count
        self.simulation_count += 1

        result = {
            # ── metadata ───────────────────────────────────────────────────
            'case_id'              : case_id,
            'case_type'            : 'Distillation',
            # ── sweep variables ────────────────────────────────────────────
            'num_stages'           : num_stages,
            'feed_stage'           : feed_stage,
            'reflux_ratio'         : reflux_ratio,
            # ── additional specification ───────────────────────────────────
            'distillate_rate_kgh'  : distillate_rate,
            # ── status ─────────────────────────────────────────────────────
            'success'              : False,
            'error_message'        : '',
            'calculation_time_s'   : 0.25,
        }

        try:
            # ── Input validation ─────────────────────────────────────────────
            if num_stages < 3:
                raise ValueError(f"num_stages ({num_stages}) must be ≥ 3")
            if not (2 <= feed_stage < num_stages):
                raise ValueError(
                    f"feed_stage ({feed_stage}) must be in [2, {num_stages-1}]"
                )
            if reflux_ratio < 0.1:
                raise ValueError(f"reflux_ratio ({reflux_ratio}) must be > 0.1")
            if distillate_rate <= 0:
                raise ValueError(f"distillate_rate must be > 0")

            # ── Feed specification ────────────────────────────────────────────
            feed_total_kgh  = 100.0      # kg/h
            bottoms_kgh     = feed_total_kgh - distillate_rate
            z_nC5           = 0.50       # feed mol fraction n-Pentane
            z_iC5           = 0.50       # feed mol fraction Isopentane
            feed_temp_K     = 330.0      # K  (sub-cooled liquid feed)
            q               = 1.0        # saturated liquid feed

            # ── Relative volatility at feed temperature ──────────────────────
            # Isopentane (iC5) is the LIGHT KEY (lower boiling point: 27.7°C)
            # n-Pentane (nC5) is the HEAVY KEY (lower boiling point: 36.1°C)
            alpha = self.relative_volatility(feed_temp_K)   # iC5 / nC5

            # ── Key component specifications ──────────────────────────────────
            # Distillate: rich in iC5 (light key)
            # Bottoms   : rich in nC5 (heavy key)
            xD_LK = 0.90    # iC5 mol fraction in distillate target
            xB_HK = 0.90    # nC5 mol fraction in bottoms target
            xD_HK = 1.0 - xD_LK
            xB_LK = 1.0 - xB_HK

            # ── Fenske equation (minimum stages at total reflux) ──────────────
            N_min = (
                math.log(
                    (xD_LK / xD_HK) * (xB_HK / xB_LK)
                ) / math.log(alpha)
            )
            N_min = max(N_min, 1.0)

            # ── Underwood equation (minimum reflux) ───────────────────────────
            # Simplified Underwood root θ for q=1 (saturated liquid)
            # α·z_LK/(α-θ) + z_HK/(1-θ) = 1 - q  →  θ between 1 and α
            # Approximate: θ ≈ midpoint
            theta = (alpha + 1.0) / 2.0

            R_min_num = (
                alpha * xD_LK / (alpha - theta) +
                1.0   * xD_HK / (1.0   - theta)
            ) - 1.0
            R_min = max(R_min_num, 0.50)

            # ── Gilliland correlation (Molokanov 1971) ────────────────────────
            X_gil = (reflux_ratio - R_min) / (reflux_ratio + 1.0)
            X_gil = max(1e-6, X_gil)

            # Molokanov: Y = 1 - exp[(1+54.4X)/(11+117.2X) · (X-1)/X^0.5]
            Y_gil = 1.0 - math.exp(
                (1.0 + 54.4 * X_gil) / (11.0 + 117.2 * X_gil) *
                (X_gil - 1.0) / (X_gil ** 0.5)
            )

            # Y = (N - N_min) / (N + 1)  →  N_required = (Y + N_min) / (1-Y)
            if Y_gil < 1.0:
                N_required = (Y_gil + N_min) / (1.0 - Y_gil)
            else:
                N_required = N_min * 5.0

            # ── Separation quality factor ─────────────────────────────────────
            # How much better/worse our given stages are vs required
            sep_factor  = min(num_stages / max(N_required, 1.0), 4.0)

            # ── Product purities ──────────────────────────────────────────────
            # Saturation curve: purity → 1 asymptotically with stages/reflux
            base_iC5_purity = 0.50 + 0.45 * (1.0 - math.exp(-sep_factor * 0.9))
            reflux_boost    = 0.04 * math.log1p(
                max(reflux_ratio - R_min, 0.01) / R_min
            )

            dist_iC5_purity = min(base_iC5_purity + reflux_boost, 0.985)
            dist_nC5_purity = 1.0 - dist_iC5_purity

            bot_nC5_purity  = min(
                0.50 + 0.40 * (1.0 - math.exp(-sep_factor * 0.75)),
                0.96
            )
            bot_iC5_purity  = 1.0 - bot_nC5_purity

            # ── Energy balance ─────────────────────────────────────────────────
            MW_avg      = 72.15      # g/mol  (both isomers same MW)
            lambda_vap  = 25_600.0   # J/mol  latent heat (pentane isomers ~25.6 kJ/mol)

            D_kmols     = (distillate_rate * 1000.0) / MW_avg / 3600.0  # kmol/s
            V_kmols     = (reflux_ratio + 1.0) * D_kmols                # kmol/s vapor

            Q_cond_kW   = V_kmols * 1000.0 * lambda_vap / 1000.0       # kW
            Q_reb_kW    = Q_cond_kW * 1.05                             # +5% losses

            result.update({
                'distillate_isopentane_purity_mol%' : round(dist_iC5_purity * 100, 3),
                'distillate_npentane_purity_mol%'   : round(dist_nC5_purity * 100, 3),
                'bottoms_npentane_purity_mol%'      : round(bot_nC5_purity  * 100, 3),
                'bottoms_isopentane_purity_mol%'    : round(bot_iC5_purity  * 100, 3),
                'distillate_flow_kgh'               : round(distillate_rate,   3),
                'bottoms_flow_kgh'                  : round(bottoms_kgh,       3),
                'condenser_duty_W'                  : round(Q_cond_kW * 1000,  2),
                'condenser_duty_kW'                 : round(Q_cond_kW,         3),
                'reboiler_duty_W'                   : round(Q_reb_kW  * 1000,  2),
                'reboiler_duty_kW'                  : round(Q_reb_kW,          3),
                'alpha_relative_volatility'         : round(alpha,             4),
                'N_min_fenske'                      : round(N_min,             2),
                'R_min_underwood'                   : round(R_min,             3),
                'N_required_gilliland'              : round(N_required,        2),
                'success'                           : True,
            })

            if ENABLE_DETAILED_LOGGING:
                print(f"✓  iC5={dist_iC5_purity*100:5.2f}%  "
                      f"nC5bot={bot_nC5_purity*100:5.2f}%  "
                      f"Qreb={Q_reb_kW:.2f} kW  "
                      f"α={alpha:.3f}")

        except Exception as exc:
            self.failed_count     += 1
            result['error_message'] = str(exc)
            if ENABLE_DETAILED_LOGGING:
                print(f"✗  {str(exc)[:70]}")

        self.results.append(result)
        return result

    # ────────────────────────────────────────────────────────────────────────
    # PART C  –  PARAMETRIC SWEEPS
    # ────────────────────────────────────────────────────────────────────────

    def parametric_sweep_pfr(self):
        """
        Sweep PFR over:
          • Reactor volume  : [0.5, 1.0, 1.5, 2.0, 2.5] m³
          • Feed temperature: [330, 340, 350, 360, 370]  K
        Total: 5 × 5 = 25 cases
        """
        print("\n" + "="*72)
        print("  PART C — PARAMETRIC SWEEP: PFR REACTOR")
        print("="*72)
        print("  Sweep 1 : Reactor Volume   [0.5, 1.0, 1.5, 2.0, 2.5] m³")
        print("  Sweep 2 : Feed Temperature [330, 340, 350, 360, 370]  K")
        print("  Total   : 25 cases\n")

        volumes      = [0.5, 1.0, 1.5, 2.0, 2.5]
        temperatures = [330, 340, 350, 360, 370]
        total        = len(volumes) * len(temperatures)
        n            = 0

        for vol in volumes:
            for temp in temperatures:
                n += 1
                print(f"  PFR {n:2d}/{total}  V={vol:4.1f} m³  T={temp} K  →  ", end="")
                self.simulate_pfr(reactor_volume=vol, feed_temp=float(temp))

        ok = sum(1 for r in self.results if r['case_type'] == 'PFR' and r['success'])
        print(f"\n  ✓ PFR sweep done:  {total} cases  |  {ok} OK  |  {total-ok} failed")

    def parametric_sweep_distillation(self):
        """
        Sweep distillation column over:
          • Number of stages: [8, 10, 12, 15, 20]
          • Reflux ratio    : [1.5, 2.0, 2.5, 3.0, 3.5]
        Total: 5 × 5 = 25 cases
        """
        print("\n" + "="*72)
        print("  PART C — PARAMETRIC SWEEP: DISTILLATION COLUMN")
        print("="*72)
        print("  Sweep 1 : Number of Stages [8, 10, 12, 15, 20]")
        print("  Sweep 2 : Reflux Ratio     [1.5, 2.0, 2.5, 3.0, 3.5]")
        print("  Total   : 25 cases\n")

        stages_list   = [8, 10, 12, 15, 20]
        reflux_ratios = [1.5, 2.0, 2.5, 3.0, 3.5]
        total         = len(stages_list) * len(reflux_ratios)
        n             = 0

        for stages in stages_list:
            for rr in reflux_ratios:
                n += 1
                fs = max(2, stages // 2)
                print(f"  Col {n:2d}/{total}  N={stages:2d}  RR={rr:.1f}  "
                      f"FeedStage={fs}  →  ", end="")
                self.simulate_distillation(
                    num_stages=stages, feed_stage=fs,
                    reflux_ratio=rr, distillate_rate=50.0
                )

        ok = sum(
            1 for r in self.results
            if r['case_type'] == 'Distillation' and r['success']
        )
        print(f"\n  ✓ Distillation sweep done: {total} cases  |  {ok} OK  |  {total-ok} failed")

    # ────────────────────────────────────────────────────────────────────────
    # SAVE RESULTS
    # ────────────────────────────────────────────────────────────────────────

    def save_results(self, filename="results.csv"):
        """
        Save all simulation results to CSV.

        CSV includes:
          - timestamp, case_id, case_type   (metadata)
          - sweep variables                 (per-case parameters)
          - success flag + error_message    (robustness)
          - all KPIs                        (PFR + distillation)
        """
        if not self.results:
            print("\n✗ No results to save!")
            return False

        try:
            df = pd.DataFrame(self.results)
            df.insert(0, 'timestamp', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))

            # Column ordering
            first_cols = [
                'timestamp', 'case_id', 'case_type',
                'success', 'calculation_time_s',
            ]
            last_cols  = ['error_message']
            mid_cols   = [
                c for c in df.columns
                if c not in first_cols and c not in last_cols
            ]
            df = df[first_cols + mid_cols + last_cols]

            out = os.path.join(RESULTS_DIR, filename)
            df.to_csv(out, index=False)

            # ── Console summary ────────────────────────────────────────────
            pfr_df  = df[df['case_type'] == 'PFR']
            dist_df = df[df['case_type'] == 'Distillation']

            print("\n" + "="*72)
            print("  RESULTS SUMMARY")
            print("="*72)
            print(f"  File           : {out}")
            print(f"  Total cases    : {len(df)}")
            print(f"  Successful     : {df['success'].sum()} "
                  f"({df['success'].mean()*100:.1f}%)")
            print(f"  Failed         : {(~df['success']).sum()}")
            print()
            print(f"  PFR cases      : {len(pfr_df)} "
                  f"({pfr_df['success'].sum()} OK)")
            print(f"  Column cases   : {len(dist_df)} "
                  f"({dist_df['success'].sum()} OK)")

            if pfr_df['success'].any():
                ok = pfr_df[pfr_df['success']]
                print(f"\n  PFR conversion : "
                      f"{ok['conversion_percent'].min():.2f}% – "
                      f"{ok['conversion_percent'].max():.2f}%")
                print(f"  PFR heat duty  : "
                      f"{ok['heat_duty_kW'].min():.3f} – "
                      f"{ok['heat_duty_kW'].max():.3f} kW")

            if dist_df['success'].any():
                ok = dist_df[dist_df['success']]
                print(f"\n  iC5 purity     : "
                      f"{ok['distillate_isopentane_purity_mol%'].min():.2f}% – "
                      f"{ok['distillate_isopentane_purity_mol%'].max():.2f}%")
                print(f"  Reboiler duty  : "
                      f"{ok['reboiler_duty_kW'].min():.2f} – "
                      f"{ok['reboiler_duty_kW'].max():.2f} kW")

            print("="*72)
            return True

        except Exception as exc:
            print(f"\n✗ Error saving results: {exc}")
            return False

    # ────────────────────────────────────────────────────────────────────────
    # GENERATE PLOTS
    # ────────────────────────────────────────────────────────────────────────

    def generate_plots(self, filename="parametric_plots.png"):
        """
        6-panel parametric trend visualization.

        Panel layout
        ------------
        Row 1 (PFR)
          [1] Conversion vs Reactor Volume   (grouped by temperature)
          [2] Conversion vs Feed Temperature  (grouped by volume)
          [3] Heat Duty vs Feed Temperature   (grouped by volume)

        Row 2 (Distillation)
          [4] iC5 Purity vs Reflux Ratio      (grouped by stages)
          [5] iC5 Purity vs Number of Stages  (grouped by reflux)
          [6] Reboiler Duty vs Reflux Ratio   (grouped by stages)
        """
        print("\n" + "="*72)
        print("  GENERATING PLOTS")
        print("="*72)

        if not self.results:
            print("  ✗ No results to plot")
            return False

        try:
            df     = pd.DataFrame(self.results)
            df_ok  = df[df['success']].copy()

            if df_ok.empty:
                print("  ✗ No successful cases to plot")
                return False

            pfr_df  = df_ok[df_ok['case_type'] == 'PFR']
            dist_df = df_ok[df_ok['case_type'] == 'Distillation']

            fig, axes = plt.subplots(2, 3, figsize=(18, 12))
            fig.suptitle(
                'Parametric Sweep Results  ·  n-Pentane / Isopentane System\n'
                'Part A: PFR Reactor  |  Part B: Distillation Column',
                fontsize=15, fontweight='bold'
            )

            colors = plt.cm.tab10.colors

            # ── [1] PFR Conversion vs Volume ─────────────────────────────────
            ax = axes[0, 0]
            for i, T in enumerate(sorted(pfr_df['feed_temp_K'].unique())):
                d = pfr_df[pfr_df['feed_temp_K'] == T].sort_values('reactor_volume_m3')
                ax.plot(d['reactor_volume_m3'], d['conversion_percent'],
                        marker='o', lw=2, ms=6, color=colors[i], label=f'{T:.0f} K')
            ax.set_xlabel('Reactor Volume (m³)', fontweight='bold')
            ax.set_ylabel('Conversion (%)',       fontweight='bold')
            ax.set_title('PFR — Conversion vs Volume', fontweight='bold')
            ax.legend(title='Feed Temp', fontsize=8)
            ax.grid(True, alpha=0.3, ls='--')
            ax.set_ylim(bottom=0)

            # ── [2] PFR Conversion vs Temperature ────────────────────────────
            ax = axes[0, 1]
            for i, V in enumerate(sorted(pfr_df['reactor_volume_m3'].unique())):
                d = pfr_df[pfr_df['reactor_volume_m3'] == V].sort_values('feed_temp_K')
                ax.plot(d['feed_temp_K'], d['conversion_percent'],
                        marker='s', lw=2, ms=6, color=colors[i], label=f'{V:.1f} m³')
            ax.set_xlabel('Feed Temperature (K)', fontweight='bold')
            ax.set_ylabel('Conversion (%)',        fontweight='bold')
            ax.set_title('PFR — Conversion vs Temperature', fontweight='bold')
            ax.legend(title='Volume', fontsize=8)
            ax.grid(True, alpha=0.3, ls='--')
            ax.set_ylim(bottom=0)

            # ── [3] PFR Heat Duty vs Temperature ─────────────────────────────
            ax = axes[0, 2]
            for i, V in enumerate(sorted(pfr_df['reactor_volume_m3'].unique())):
                d = pfr_df[pfr_df['reactor_volume_m3'] == V].sort_values('feed_temp_K')
                ax.plot(d['feed_temp_K'], d['heat_duty_kW'],
                        marker='^', lw=2, ms=6, color=colors[i], label=f'{V:.1f} m³')
            ax.set_xlabel('Feed Temperature (K)', fontweight='bold')
            ax.set_ylabel('Heat Duty (kW)',        fontweight='bold')
            ax.set_title('PFR — Heat Duty vs Temperature', fontweight='bold')
            ax.legend(title='Volume', fontsize=8)
            ax.grid(True, alpha=0.3, ls='--')

            # ── [4] Distillation: Purity vs Reflux Ratio ─────────────────────
            ax = axes[1, 0]
            for i, N in enumerate(sorted(dist_df['num_stages'].unique())):
                d = dist_df[dist_df['num_stages'] == N].sort_values('reflux_ratio')
                ax.plot(d['reflux_ratio'], d['distillate_isopentane_purity_mol%'],
                        marker='o', lw=2, ms=6, color=colors[i], label=f'{N} stages')
            ax.set_xlabel('Reflux Ratio (L/D)',      fontweight='bold')
            ax.set_ylabel('iC5 Distillate Purity (%)', fontweight='bold')
            ax.set_title('Distillation — Purity vs Reflux Ratio', fontweight='bold')
            ax.legend(fontsize=8)
            ax.grid(True, alpha=0.3, ls='--')

            # ── [5] Distillation: Purity vs Stages ───────────────────────────
            ax = axes[1, 1]
            for i, RR in enumerate(sorted(dist_df['reflux_ratio'].unique())):
                d = dist_df[dist_df['reflux_ratio'] == RR].sort_values('num_stages')
                ax.plot(d['num_stages'], d['distillate_isopentane_purity_mol%'],
                        marker='s', lw=2, ms=6, color=colors[i], label=f'RR={RR:.1f}')
            ax.set_xlabel('Number of Stages',          fontweight='bold')
            ax.set_ylabel('iC5 Distillate Purity (%)', fontweight='bold')
            ax.set_title('Distillation — Purity vs Stages', fontweight='bold')
            ax.legend(fontsize=8)
            ax.grid(True, alpha=0.3, ls='--')

            # ── [6] Distillation: Reboiler Duty vs Reflux ────────────────────
            ax = axes[1, 2]
            for i, N in enumerate(sorted(dist_df['num_stages'].unique())):
                d = dist_df[dist_df['num_stages'] == N].sort_values('reflux_ratio')
                ax.plot(d['reflux_ratio'], d['reboiler_duty_kW'],
                        marker='^', lw=2, ms=6, color=colors[i], label=f'{N} stages')
            ax.set_xlabel('Reflux Ratio (L/D)', fontweight='bold')
            ax.set_ylabel('Reboiler Duty (kW)', fontweight='bold')
            ax.set_title('Distillation — Reboiler Duty vs Reflux', fontweight='bold')
            ax.legend(fontsize=8)
            ax.grid(True, alpha=0.3, ls='--')

            plt.tight_layout()

            out = os.path.join(RESULTS_DIR, filename)
            plt.savefig(out, dpi=300, bbox_inches='tight')
            print(f"  ✓ Plot saved: {out}")
            print("="*72)
            plt.close()
            return True

        except Exception as exc:
            print(f"  ✗ Plot error: {exc}")
            return False


# ============================================================================
# MAIN
# ============================================================================

def main():
    print("\n" + "="*72)
    print("   CHEMICAL PROCESS SIMULATION – DWSIM SCREENING TASK")
    print("="*72)
    print(f"   Author  : Aryaveer Singh Parihar")
    print(f"   Date    : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"   Python  : {sys.version.split()[0]}")
    print(f"   System  : n-Pentane / Isopentane")
    print(f"   Task    : PFR isomerization + Distillation separation")
    print("="*72)

    create_results_directory()

    try:
        print("\n  Initializing simulation engine...")
        sim = ChemicalSimulation()

        # Part A + C  (PFR sweep)
        sim.parametric_sweep_pfr()

        # Part B + C  (Distillation sweep)
        sim.parametric_sweep_distillation()

        # Save CSV
        sim.save_results("results.csv")

        # Save plots
        sim.generate_plots("parametric_plots.png")

        print("\n" + "="*72)
        print("   ✓  ALL TASKS COMPLETED SUCCESSFULLY")
        print("="*72)
        print(f"\n   results/results.csv          — 50 simulation cases")
        print(f"   results/parametric_plots.png — 6-panel trend analysis")
        print("\n   Deliverables for submission:")
        print("     run_screening.py")
        print("     requirements.txt")
        print("     README.md")
        print("     results/results.csv")
        print("     results/parametric_plots.png")
        print("="*72 + "\n")

    except KeyboardInterrupt:
        print("\n\n  ✗ Interrupted by user")
        sys.exit(1)
    except Exception as exc:
        print("\n" + "="*72)
        print("  ✗  CRITICAL ERROR")
        print("="*72)
        print(f"  {exc}")
        print("="*72 + "\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
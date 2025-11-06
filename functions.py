import csv
import json
import numpy as np
from typing import Dict, Any
from scipy.interpolate import interp1d

def load_renewables_csv(path: str) -> Dict[str, Any]:
    """
    Loads a Renewables.ninja-style CSV file with the following structure:
    - First 2 rows: ignored
    - Third row: JSON (may start with '#'), stored under 'params'
    - Fourth row: column headers for data
    - Remaining rows: numeric data, returned as NumPy arrays
    """
    data: Dict[str, Any] = {}

    with open(path, mode='r', encoding='utf-8') as f:
        reader = csv.reader(f)
        # Skip first two rows
        next(reader)
        next(reader)

        # Third row: parse as JSON
        params_row = next(reader)

        # Fourth row: headers
        headers = next(reader)

        # Remaining rows: data
        data = {header: [] for header in headers}
        for row in reader:
            for header, value in zip(headers, row):
                try:
                    value = float(value)
                except ValueError:
                    pass
                data[header].append(value)

        # Convert lists to NumPy arrays
        for key, values in data.items():
            data[key] = np.array(values)

    return data


def load_electricity_series_simple(file_path):
    """
    Reads a 15-minute time series file and returns hourly data.
    Each row in the output array: [hour, value]
    Output shape: (24, 2)
    """
    data = []
    time_counter = 0  # minutes since 0:00

    with open(file_path, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            try:
                _, _, value = line.split(',')
                # Take only every 4th row (0:00, 1:00, 2:00, ...)
                if i % 4 == 0:
                    hour = time_counter // 60  # convert minutes to hours
                    data.append([hour, float(value)])
                time_counter += 15
            except ValueError:
                print(f"Skipping malformed line: {line}")

    return np.array(data)

def calc_daily_mean(quantity):

    daily_mean = quantity.reshape(365, 24).mean(axis=1)

    return daily_mean


# def Pch(Pch_data, t):
#     Pch = interp1d(t_data, Pch_data, kind='linear', fill_value="extrapolate")
#     Pch_t = Pch(t)
#     return Pch

# def Pdis(Pdis_data, t):
#     Pdis = interp1d(t_data, Pdis_data, kind='linear', fill_value="extrapolate")
#     Pdis_t = Pdis(t)
#     return Pdis_t

# def dE_dt(t, E, Pch, Pdis, eta_ch, eta_dis, r_self):
#     return eta_ch * Pch(t) - (1/eta_dis) * Pdis(t) - r_self * E


def collector_efficiency(T_storage, T_amb, eta_0, a1, a2, irradiance):
    """
    Compute solar thermal collector efficiency as function of T_storage.
    """
    deltaT = T_storage - T_amb
    eta = eta_0 - a1 * deltaT / irradiance - a2 * (deltaT**2) / irradiance
    eta = np.maximum(eta, 0)  # non negative eta
    return eta

def collector_output(T_storage, T_amb, eta_0, a1, a2, solar_irradiance, collector_area):
    eta = collector_efficiency(T_storage, T_amb, eta_0, a1, a2, solar_irradiance)
    Q = eta * solar_irradiance * collector_area
    return Q

def heat_pump_givenQ(T_storage, T_amb, Q_heat_target=5000, eta_sys=0.5):
    """
    Compute electricity demand and produced heat for a heat pump
    given storage (sink) and ambient (source) temperatures.
    """
    
    # Convert to Kelvin
    T_sink_K = T_storage + 273.15
    T_source_K = T_amb + 273.15

    # Avoid invalid (source hotter than sink)
    invalid_mask = T_sink_K <= T_source_K

    # Carnot COP
    COP_carnot = T_sink_K / (T_sink_K - T_source_K)

    print(COP_carnot)

    # Realistic COP
    COP_real = eta_sys * COP_carnot

    print(COP_real)

    # Apply invalid mask
    COP_real[invalid_mask] = np.nan

    # Electric demand
    P_el = Q_heat_target / COP_real
    P_el[invalid_mask] = np.nan

    # Thermal output array (same shape)
    Q_heat = np.full_like(T_storage, Q_heat_target, dtype=float)
    Q_heat[invalid_mask] = np.nan

    return P_el, Q_heat, COP_real


def heat_pump_givenP(T_storage, T_amb, P_el=2000, eta_sys=0.5):
    """
    Compute produced heat and COP for a heat pump
    given electrical power input and storage/ambient temperatures.
    """

    # Convert to arrays
    T_storage = np.asarray(T_storage)
    T_sink_K = T_storage + 273.15
    T_source_K = T_amb + 273.15

    # Invalid cases (source >= sink)
    invalid_mask = T_sink_K <= T_source_K

    # Carnot COP
    COP_carnot = T_sink_K / (T_sink_K - T_source_K)


    # Realistic COP
    COP_real = eta_sys * COP_carnot
    COP_real[invalid_mask] = np.nan


    # Compute heat output
    Q_heat = P_el * COP_real

    # Make P_el an array of same shape (for convenience)
    P_el_arr = np.full_like(T_storage, P_el, dtype=float)
    P_el_arr[invalid_mask] = np.nan

    return Q_heat, P_el_arr, COP_real


def pv_power(solar_irradiance, pv_area, eta_pv):
    """
    Compute electrical power produced by a PV system on a roof.
    """
    # Electrical power
    P_pv = solar_irradiance * pv_area * eta_pv

    return P_pv
  

import numpy as np
import matplotlib.pyplot as plt


def plot_kW_vs_time(time, kW):


    plt.figure(figsize=(10,2))

    plt.plot(time, kW)
    
    plt.xlabel('Days')
    plt.ylabel('kW')
    plt.xlim(time[0], time[-1])
    plt.ylim(bottom=0)



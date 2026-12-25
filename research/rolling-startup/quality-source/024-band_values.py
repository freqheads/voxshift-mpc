def band_values(audio, rate):
    n, hop, edges = settings(rate)
    return band_energy_db(np.asarray(audio, np.float64), rate, edges,
                          nperseg=n, noverlap=n-hop, power_floor=1e-14)
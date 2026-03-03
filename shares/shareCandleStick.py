import tablib
import numpy as np

#sample data for testing
data = np.array([1,2,3,4,5,6,7,8,9,10])

sma = tablib.SMA(data,timeperiod=3)

print("Simple moving average:", sma)
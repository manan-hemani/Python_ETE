import pandas as pd
import numpy as np

data = pd.read_csv("StudentPerformanceFactors.csv")
print("1. The first 10 students details\n")
print(data.head(10))

print("2. Dataset information\n")
print(data.info())


print("3. handling missing values\n")
data.fillna(data, inplace=True)
print(data)

print("4. Numpy operations\n")
print("Mean of exam score: ", data["Exam_Score"].mean())
print("Median of exam score: ", data["Exam_Score"].median())
print("Standard Deviation of exam score: ", data["Exam_Score"].std())
print("Maximum exam score: ", data["Hours_Studied"].max())
print("Minimum exam score: ", data["Hours_Studied"].min())
above_80 = data[data["Exam_Score"] > 80]
print("Number Student score above 80: ", len(above_80))

print("5. Column calculations\n")
data["Score_per_Hour"] = data["Exam_Score"] / data["Hours_Studied"]
data["Performance_category"] = np.where(
    data["Exam_Score"] >= 80,
    "Excellent",
    np.where(data["Exam_Score"] >= 60, "Good", "Needs Improvement"),
)

print("displaying the parts of new column data\n")
print(data["Score_per_Hour"].head())
print(data["Performance_category"].head())

data.to_csv("NewStudentPerformanceFactors.csv")

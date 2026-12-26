# PikRakshak AI: Explainable Crop Disease Detection

Detects crop leaf diseases from a photo and shows which part of the leaf influenced the decision.

## Features
- MobileNetV2 transfer learning on PlantVillage (38 classes, 14 crops)
- Grad-CAM and LIME explanations
- Photo upload or camera input
- Disease information in Marathi, Hindi and English, with audio
- Downloadable HTML report
- Login with salted password hashing (SQLite)

## Results on the test set (8,146 images)
| Metric | Value |
|---|---|
| Accuracy | 96.17% |
| Macro F1 | 0.950 |
| Weighted F1 | 0.962 |

Per-class scores are in `report.txt`.

![Confusion matrix](confusion_matrix.png)

## Run
```
pip install -r requirements.txt
streamlit run app.py
```
Create an account on the first screen, then log in. Audio needs an internet connection.

## Training
`train.py` was run on Google Colab (T4 GPU) with a 70/15/15 split.
```
git clone --depth 1 --filter=blob:none --sparse https://github.com/spMohanty/PlantVillage-Dataset.git
cd PlantVillage-Dataset && git sparse-checkout set raw/color && cd ..
python train.py PlantVillage-Dataset/raw/color output
```

## Limitations
- PlantVillage photos have plain backgrounds, so accuracy on field photos can be lower.
- Photos of the same leaf may fall in both training and test sets, which can raise the test score.
- Crops outside the dataset cannot be identified and may be classified wrongly.
- Disease information is general and has not been reviewed by an agriculture expert.

using System;
using UnityEngine;

namespace ShadeLA
{
    // A map from the analysis (Resources/Districts/<key>/, drawn by analysis/report/city_figures.py),
    // shown in the "Analysis maps" popup of the view it belongs to. Listed by DistrictUI.CityFigures.
    [Serializable]
    public class AnalysisFigure
    {
        public ViewMode view;
        public Texture2D image;
        public string title;
        [TextArea] public string caption;
    }
}

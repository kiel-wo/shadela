using UnityEngine;

namespace ShadeLA
{
    // 500 m Blue Marble image of California and the US Southwest laid over the 2.4 km globe
    // texture, so the fly-in to Los Angeles stays sharp until the Sentinel-2 close-up takes over.
    // Same NASA mosaic as the globe, so colours match and the soft edge hides the change in resolution.
    // Made by analysis/globe_textures.py; Bbox must match PATCH_BBOX there.
    [RequireComponent(typeof(MeshFilter), typeof(MeshRenderer))]
    public class GlobePatch : MonoBehaviour
    {
        public static readonly float[] Bbox = { -127f, 26f, -104f, 44f };  // min lon, min lat, max lon, max lat
        const float SurfaceRadius = 1.0002f;  // Above the globe mesh, below the fly-in image.
        const int GridSteps = 64;

        void Awake() =>
            GetComponent<MeshFilter>().sharedMesh = Globe.BuildPatch(Bbox, SurfaceRadius, GridSteps, "GlobePatch");
    }
}

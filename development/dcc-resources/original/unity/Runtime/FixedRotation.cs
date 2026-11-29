// Original MIT template. Unity 6.0 APIs; Editor compilation/run UNVERIFIED.
// https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Transform.Rotate.html
// https://docs.unity3d.com/6000.0/Documentation/ScriptReference/Time.fixedDeltaTime.html
using UnityEngine;

namespace DevTools.Samples
{
    [DisallowMultipleComponent]
    public sealed class FixedRotation : MonoBehaviour
    {
        [SerializeField] private Vector3 degreesPerSecond = new Vector3(0f, 45f, 0f);

        private void FixedUpdate()
        {
            transform.Rotate(degreesPerSecond * Time.fixedDeltaTime, Space.Self);
        }
    }
}

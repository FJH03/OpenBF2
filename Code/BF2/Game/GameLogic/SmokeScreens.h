#pragma once

#include "../../Math/Vec3.h"
#include <algorithm>
#include <vector>

namespace dice {
namespace hfe {

// [CHOSEN, not recovered] Simulation-only visibility, independent of particle rendering.
// The engine owns the list. The AI adapter reads it in the same simulation step.
class SmokeScreens
{
public:
    void add(const Vec3& centre, float radius, double expires)
    {
        m_screens.push_back({centre, radius * radius, expires});
    }

    void expire(double now)
    {
        m_screens.erase(std::remove_if(m_screens.begin(), m_screens.end(),
            [now](const Screen& s) { return s.expires <= now; }), m_screens.end());
    }

    void clear() { m_screens.clear(); }

    // Test the finite segment, including either endpoint inside a screen.
    bool blocks(const Vec3& from, const Vec3& to) const
    {
        if (m_screens.empty())
            return false;

        const Vec3 d = {to.x - from.x, to.y - from.y, to.z - from.z};
        const float lengthSq = d.x * d.x + d.y * d.y + d.z * d.z;
        for (const Screen& s : m_screens)
        {
            const Vec3 v = {s.centre.x - from.x, s.centre.y - from.y, s.centre.z - from.z};
            const float dot = v.x * d.x + v.y * d.y + v.z * d.z;
            const float t = dot <= 0.0f ? 0.0f : (dot >= lengthSq ? 1.0f : dot / lengthSq);
            const float x = v.x - t * d.x;
            const float y = v.y - t * d.y;
            const float z = v.z - t * d.z;
            if (x * x + y * y + z * z <= s.radiusSq)
                return true;
        }
        return false;
    }

private:
    struct Screen
    {
        Vec3 centre;
        float radiusSq;
        double expires;
    };
    std::vector<Screen> m_screens;
};

extern SmokeScreens smokeScreens;

} // namespace hfe
} // namespace dice

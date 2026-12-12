// [CHOSEN, not recovered] Camera and preview rotations in degrees, with +Y up and +Z forward.
#ifndef BF2_MATH_ROTATION_H
#define BF2_MATH_ROTATION_H

#include <cmath>

namespace dice {
namespace hfe {
namespace rotation {

constexpr double radiansPerDegree = 3.14159265358979323846 / 180.0;

// Keep the phase in (-180, 180]. Retain unwrapped keyframes separately for multi-turn playback.
inline double wrapDegrees(double degrees)
{
    const double angle = std::remainder(degrees, 360.0);
    return angle == -180.0 ? 180.0 : angle;
}

// Carry the rounding loss into the next step on this axis only. A hard stop consumes any overshoot.
inline double advanceDegrees(double angle, double delta, double& residual, double limit = 0.0)
{
    if (limit == 0.0)
        delta = wrapDegrees(delta);
    if (delta == 0.0 && (limit == 0.0 || std::fabs(angle) <= limit))
        return angle;
    const double corrected = delta + residual;
    const double sum = angle + corrected;
    if (limit > 0.0 && std::fabs(sum) >= limit)
    {
        residual = 0.0;
        return std::copysign(limit, sum);
    }
    residual = corrected - (sum - angle);
    return limit > 0.0 ? sum : wrapDegrees(sum);
}

struct Quaternion
{
    double x, y, z, w;
};

inline double dot(const Quaternion& a, const Quaternion& b)
{
    return a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w;
}

// Leave zero and non-finite inputs untouched. Scale first so squaring cannot overflow or underflow the norm.
inline bool normalize(Quaternion& q)
{
    if (!std::isfinite(q.x) || !std::isfinite(q.y) || !std::isfinite(q.z) || !std::isfinite(q.w))
        return false;
    const double scale = std::fmax(std::fmax(std::fabs(q.x), std::fabs(q.y)),
                                   std::fmax(std::fabs(q.z), std::fabs(q.w)));
    if (scale == 0.0)
        return false;
    const Quaternion scaled = { q.x / scale, q.y / scale, q.z / scale, q.w / scale };
    const double inv = 1.0 / std::sqrt(dot(scaled, scaled));
    q = { scaled.x * inv, scaled.y * inv, scaled.z * inv, scaled.w * inv };
    return true;
}

inline Quaternion sameHemisphere(Quaternion q, const Quaternion& reference)
{
    if (dot(q, reference) < 0.0)
        q = { -q.x, -q.y, -q.z, -q.w };
    return q;
}

// Short-arc normalized linear interpolation. Invalid endpoints or t outside [0, 1] leave out unchanged.
inline bool nlerp(Quaternion a, Quaternion b, double t, Quaternion& out)
{
    if (!(t >= 0.0 && t <= 1.0) || !normalize(a) || !normalize(b))
        return false;
    b = sameHemisphere(b, a);
    const double s = 1.0 - t;
    Quaternion q = { s * a.x + t * b.x, s * a.y + t * b.y, s * a.z + t * b.z, s * a.w + t * b.w };
    if (!normalize(q))
        return false;
    out = q;
    return true;
}

struct YawPitch
{
    double yaw = 0.0;
    double pitch = 0.0;

    // A zero limit allows continuous pitch. A camera limit in (0, 90] saturates without storing overshoot.
    bool advance(double deltaYaw, double deltaPitch, double pitchLimit = 0.0)
    {
        if (!std::isfinite(deltaYaw) || !std::isfinite(deltaPitch) || !(pitchLimit >= 0.0 && pitchLimit <= 90.0))
            return false;
        yaw = advanceDegrees(yaw, deltaYaw, yawResidual);
        pitch = advanceDegrees(pitch, deltaPitch, pitchResidual, pitchLimit);
        return true;
    }

    // Absolute placements start a new accumulation, independent of any preceding mouse motion.
    bool set(double yawDegrees, double pitchDegrees, double pitchLimit = 0.0)
    {
        YawPitch next;
        if (!next.advance(yawDegrees, pitchDegrees, pitchLimit))
            return false;
        *this = next;
        return true;
    }

    // Derive right from yaw even at the poles, where crossing forward with world up would be singular.
    void basis(float right[3], float up[3], float forward[3]) const
    {
        const double y = yaw * radiansPerDegree, p = pitch * radiansPerDegree;
        const double sy = std::sin(y), cy = std::cos(y);
        const double sp = std::sin(p), cp = std::fabs(pitch) == 90.0 ? 0.0 : std::cos(p);
        right[0] = static_cast<float>(cy);
        right[1] = 0.0f;
        right[2] = static_cast<float>(-sy);
        up[0] = static_cast<float>(-sy * sp);
        up[1] = static_cast<float>(cp);
        up[2] = static_cast<float>(-cy * sp);
        forward[0] = static_cast<float>(sy * cp);
        forward[1] = static_cast<float>(sp);
        forward[2] = static_cast<float>(cy * cp);
    }

    // For Quat::toMat's right/up/forward rows. The previous sample only selects the sign across a wrap.
    Quaternion quaternion(const Quaternion* previous = nullptr) const
    {
        const double y = yaw * (0.5 * radiansPerDegree), p = pitch * (0.5 * radiansPerDegree);
        const double sy = std::sin(y), cy = std::cos(y), sp = std::sin(p), cp = std::cos(p);
        Quaternion q = { sp * cy, -cp * sy, -sp * sy, cp * cy };
        normalize(q);
        return previous ? sameHemisphere(q, *previous) : q;
    }

private:
    double yawResidual = 0.0;
    double pitchResidual = 0.0;
};

// Turn the original three axes around world Y. Keep their scale and leave the destination position intact.
inline void rotateRowsY(const float base[16], double degrees, float out[16])
{
    const double angle = wrapDegrees(degrees) * radiansPerDegree;
    const double c = std::cos(angle), s = std::sin(angle);
    for (int i = 0; i < 12; i += 4)
    {
        const double x = base[i], z = base[i + 2];
        out[i] = static_cast<float>(x * c + z * s);
        out[i + 1] = base[i + 1];
        out[i + 2] = static_cast<float>(z * c - x * s);
    }
}

} // namespace rotation
} // namespace hfe
} // namespace dice

#endif // BF2_MATH_ROTATION_H

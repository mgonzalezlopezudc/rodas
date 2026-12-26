// SPDX-License-Identifier: LGPL-3.0-or-later
#include "Daylight.h"
#include <iostream>

struct Praza : DaylightScene {
    void panel(Point pos, Point u, Point v, int paint, float sun = 1)
    {
        solid.quad(pos - u - v, pos + u - v, pos + u + v, pos - u + v, rgb(paint, sun * .92), rgb(paint, sun));
    }

    void block(const std::vector<Point>& footprint, float h, bool kiosk)
    {
        // The hull is convex. Face normals point away from the centroid.
        Point center;
        for (auto v : footprint)
            center += v;
        center /= footprint.size();
        int masonry[] = { 0xe5d6be, 0xf5ebd6, 0xc9c6bf, 0xe9ddd3, 0xf0f0e9, 0xcfa88f, 0xadc2c0, 0xedece3 };
        int tile[] = { 0xb66749, 0xa05039, 0x99624c, 0x926352, 0xb67355 };
        int shops[] = { 0x214750, 0x924333, 0x235948, 0x263645, 0xa95031, 0x494240 };
        int wall = masonry[random() % 8], roof = kiosk ? 0x7d8886 : tile[random() % 5];
        int trim = shops[random() % 6], floors = std::round(h / 3);
        bool gallery = random() % 3 == 0;
        for (unsigned i = 0; i < footprint.size(); ++i) {
            Point a = footprint[i], b = footprint[(i + 1) % footprint.size()];
            auto t = b - a;
            float w = t.normalize();
            Point n = t ^ UP;
            if (n * (a - center) < 0)
                n = -n;
            auto p = (a + b) * .5;
            float sun = .81 + .26 * std::max(0.f, n * Point(.70, -.71, 0)) - .08 * n.y();
            surfaces.quad(a, b, b + UP * h, a + UP * h, rgb(wall, sun * .83), rgb(wall, sun * 1.14));
            Color dark(.06, .08, .10, .41), clear(0, 0, 0, 0);
            soft.quad(a + UP * .07, b + UP * .07, b + UP * .07 + n * 1.8, a + UP * .07 + n * 1.8, dark, clear);
            auto band = [&](float z, float depth, float ht, int tint) {
                panel(p + n * depth + UP * z, t * (w / 2), UP * ht, tint, sun);
                panel(p + n * (depth / 2) + UP * (z + ht), t * (w / 2), n * (depth / 2), tint, 1.08);
            };
            band(.28, .04, .28, 0x877f71);
            band(2.77, .08, .23, kiosk ? 0xb37332 : trim);
            band(3, .17, .08, 0xf5eddc);
            band(h, .18, .13, 0xe9e5d7);
            // Sloping roof planes, fascia, and narrow tile courses.
            auto ridge = center + UP * (h + (kiosk ? .25 : 1.75));
            auto c = rgb(roof, .96 + .23 * n.x() - .12 * n.y());
            solid.triangle(a + UP * h, b + UP * h, ridge, c, c, c * 1.06);
            if (!kiosk)
                for (int k = 1; k < 17; k++) {
                    float f = k / 18.f;
                    auto q = (p + UP * h) * (1 - f) + ridge * f;
                    panel(q + UP * .05, t * (w * (1 - f) / 2), (ridge - p - UP * h) * .003, 0x86422e, .92);
                }
            if (w < 1.1)
                continue;
            int count = std::max(1, int(w / 2.48 + .38));
            for (int j = 0; j < count; j++) {
                auto base = a + t * (w * (j + .5) / count);
                for (int f = 0; f < floors; f++) {
                    bool row = gallery && f > 0;
                    float l = (w / count) * (f ? (row ? .47 : .29) : .43);
                    float high = f ? (row ? 1.19 : .90) : 1.12;
                    auto q = base + n * (row ? .20 : .075) + UP * (3 * f + (f ? 1.54 : 1.34));
                    panel(q, t * (l + .07), UP * (high + .08), row ? 0xf9f6eb : 0x5f5e56, sun);
                    q += n * .067;
                    float intensity = (.60 + .49 * sample()) * sun;
                    auto side = t * l, up = UP * high;
                    solid.quad(q - side - up, q + side - up, q + side + up, q - side + up, rgb(0x26343e, intensity),
                        rgb(f ? 0x9fbaca : 0x627b84, intensity));
                    auto frame = q + n * .055;
                    int frameColor = f ? 0xe7e6da : 0x354148;
                    panel(frame, t * .037, up, frameColor, sun);
                    panel(frame + up * .53, side, UP * .038, frameColor, sun);
                    if (row) {
                        panel(frame + side * .52, t * .026, up, frameColor, sun);
                        panel(frame - side * .52, t * .026, up, frameColor, sun);
                        panel(frame - up * .62, side, UP * .041, frameColor, sun);
                    }
                    if (f) {
                        auto sill = q - up + n * .03;
                        panel(sill, t * (l + .12), UP * .046, 0xe2dfd3, sun);
                        panel(sill - n * .05, t * (l + .12), n * .16, 0xe9e5dc);
                        if (!row && j % 2 == 0) {
                            panel(sill + n * .16 + UP * .55, side, UP * .035, 0x373d40);
                            for (int r = -3; r <= 3; r++)
                                panel(sill + n * .16 + UP * .27 + side * (r / 3.), t * .018, UP * .27, 0x373d40);
                        }
                    } else if (j % 3 != 1) {
                        auto edge = base + UP * 2.52 + n * .48;
                        panel(edge, side, n * .46 - UP * .11, trim, 1.2);
                        panel(edge + n * .46 - UP * .18, side, UP * .072, trim);
                    }
                }
            }
        }
        if (!kiosk) {
            box(center + UP * (h + 1.83), 1.25, 1.04, 1.34, 0xb9a797);
            box(center + UP * (h + 2.55), 1.43, 1.22, .13, 0x716b69);
        }
    }

    void fountain(Point p, float r)
    {
        for (int i = 0; i < 64; i++) {
            auto a = radial(TAU * i / 64), b = radial(TAU * (i + 1) / 64);
            panel(p + (a + b) * (.5 * r) + UP * .35, (b - a) * (.51 * r), UP * .36, 0xafa89f, .9 - .16 * a.y());
            panel(p + (a + b) * (.5 * r) + UP * .73, (b - a) * (.54 * r), a * .29, 0xe4ddca);
            solid.triangle(
                p + UP * .62, p + a * r + UP * .62, p + b * r + UP * .62, rgb(0xafd9df), rgb(0x458995), rgb(0x498b95));
            if (i % 4 == 0)
                for (int j = 0; j < 10; j++) {
                    auto jet = [&](float f) { return p + a * (.52 + f * (r - .98)) + UP * (1.15 + f * (6.25 - 6.78 * f)); };
                    rod(jet(j * .1), jet((j + 1) * .1), .036, 0xe4f6fd, 4);
                }
        }
        rod(p, p + UP * 1.8, .46, 0x9c9b8e, 20);
        rod(p + UP * 1.8, p + UP * 1.96, 1.02, 0xc6cdc8, 28);
    }

    void stop(Point p, int tint, int number)
    {
        Point antenna = p + UP * 4.9;
        // The SUMO edge overlaps the stop coordinate. Put the sign beside
        // the road and extend an arm to the receiver in plan view.
        if (number == 526)
            p += Point(-1.85, -1.20, 0);
        rod(p, p + UP * 4.9, .09, 0x3b4142);
        if (number == 526)
            rod(p + UP * 4.9, antenna, .076, 0x3b4142);
        rod(antenna, antenna + UP * .75, .035, 0x25282c);
        box(antenna, .4, .34, .36, 0xe7e3dd);
        box(p + UP * 2.95, 1.36, .18, .88, 0xe9e7da);
        box(p + UP * 2.95, 1.26, .20, .78, tint);
        shade(p + UP * .04, X * .84, Y * .71, 0x242526, .42);
        // Seven-segment stop ID, readable from both sides of the square.
        const int mask[] = { 63, 6, 91, 79, 102, 109, 125, 7, 127, 111 };
        for (int sign : { -1, 1 }) {
            int k = number;
            for (int j = 1; j >= -1; j--, k /= 10) {
                auto q = p + Y * (.115 * sign) + UP * 2.95 - X * (j * .36 * sign);
                for (int i = 0; i < 7; i++)
                    if (mask[k % 10] & (1 << i)) {
                        bool horiz = i == 0 || i == 3 || i == 6;
                        auto a = q + UP * (i == 0 ? .23 : i == 3 ? -.23 : i == 6 ? 0 : (i == 1 || i == 5) ? .115 : -.115);
                        if (!horiz)
                            a += X * ((i == 1 || i == 2) ? -.12 * sign : .12 * sign);
                        panel(a, X * (horiz ? .13 : .024), UP * (horiz ? .026 : .115), 0xffffff);
                    }
            }
        }
    }

    void build()
    {
        sky();
        // Paving sits under the SUMO asphalt. Lighting and contact shadows
        // are baked into the model so it needs no renderer-specific shaders.
        for (int x = -258; x < 114; x += 2)
            for (int y = -125; y < 90; y += 2) {
                auto a = Point(x, y, -.18);
                auto c = rgb(0xd5cfbf, 1.015 + .05 * sample());
                surfaces.quad(a, a + X * 2, a + (X + Y) * 2, a + Y * 2, c, c);
            }
        std::string line, kind;
        while (std::getline(std::cin, line)) {
            std::istringstream input(line);
            input >> kind;
            const auto invalid = [&]() { return std::runtime_error("Invalid geometry: " + kind); };
            float x, y;
            if (kind == "block" || kind == "kiosk") {
                float h;
                if (!(input >> h) || h <= 0)
                    throw invalid();
                std::vector<Point> v;
                while (input >> x) {
                    if (!(input >> y))
                        throw invalid();
                    v.push_back(Point(x, y, 0));
                }
                if (!input.eof() || v.size() < 3)
                    throw invalid();
                block(v, h, kind == "kiosk");
                continue;
            }
            if (!(input >> x >> y))
                throw invalid();
            Point p(x, y, 0);
            if (kind == "tree")
                plantTree(p);
            else if (kind == "fountain") {
                float r;
                if (!(input >> r))
                    throw invalid();
                fountain(p, r);
            }
            else if (kind == "bench") {
                box(p + UP * .47, 1.8, .51, .11, 0x815e43);
                box(p + UP * .72 + Y * .23, 1.8, .08, .51, 0xa48054);
                for (int s : { -1, 1 })
                    box(p + UP * .23 + X * (s * .63), .07, .42, .46, 0x424440);
            }
            else if (kind == "street_lamp") {
                rod(p, p + UP * 5.2, .063, 0x393e42);
                rod(p + UP * 5.1, p + UP * 5.76, .22, 0xdddfd3);
                rod(p + UP * 5.76, p + UP * 5.84, .32, 0x394147);
            }
            else if (kind == "stripe" || kind == "kerb") {
                if (!(input >> x >> y))
                    throw invalid();
                auto v = Point(x, y, 0);
                if (kind == "stripe")
                    panel(p + UP * .054, v * 1.32, (v ^ UP) * .207, 0xe3e1d7);
                else {
                    auto n = v - p;
                    n.normalize();
                    panel((p + v) / 2 + UP * .055, (v - p) * .51, (n ^ UP) * .13, 0xdedbcf);
                }
            }
            else if (kind == "asphalt" || kind == "grass" || kind == "shadow") {
                float x2, y2, x3, y3;
                if (!(input >> x2 >> y2 >> x3 >> y3))
                    throw invalid();
                auto z = kind == "shadow" ? .09 : -.09;
                Mesh& mesh = kind == "shadow" ? soft : kind == "grass" ? surfaces : solid;
                Color c = kind == "shadow" ? Color(.085, .12, .17, .35) : rgb(kind == "grass" ? 0x98b569 : 0x575a5c);
                mesh.triangle(p + UP * z, Point(x2, y2, z), Point(x3, y3, z), c, c, c);
            }
            else
                throw invalid();
        }
        // Same horizontal coordinates as the two stops in acoruna/omnetpp.ini.
        stop(Point(-57.95, 15, 0), 0x00766e, 186);
        stop(Point(0, 0, 0), 0xb84416, 526);
        save("coruna.osgb");
    }
};

int main()
{
    Praza square;
    square.build();
}

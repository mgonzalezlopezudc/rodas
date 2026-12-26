// SPDX-License-Identifier: LGPL-3.0-or-later
#include "Daylight.h"

struct District : DaylightScene {
    Point origin;
    std::ofstream environment;
    int objectId = 0;

    static std::string xyz(Point p)
    {
        std::ostringstream out;
        out << p.x() << " " << p.y() << " " << p.z();
        return out.str();
    }

    // Write INET volumes in the same scene coordinates as the rendered meshes.
    void volume(const char *name, Point center, const std::string& shape, const char *material, float heading = 0)
    {
        ++objectId;
        environment << "    <object id=\"" << objectId << "\" name=\"" << name << "-" << objectId
                    << "\" position=\"center " << xyz(center+origin) << "\" shape=\""
                    << shape
                    << "\" orientation=\"" << heading << " 0 0\" material=\"" << material << "\"/>\n";
    }

    void obstacle(const char *name, Point center, Point size, const char *material, float heading = 0)
    {
        volume(name, center, "cuboid " + xyz(size), material, heading);
    }

    void gantry()
    {
        Model model;
        Point head(0, 0, 5.4), base(3.38, -3.38, 0);
        model.rod(base, base+head, 0.095, 0x777a78);
        obstacle("gantry-mast", base+head/2, Point(0.19,0.19,head.z()), "aluminium");
        model.rod(base+head, head, 0.075, 0x777a78);
        obstacle("gantry-arm", head+base/2, Point(base.length(),0.15,0.15), "aluminium", -45);
        model.box(head, 0.52, 0.36, 0.56, 0xa2a5a4);
        obstacle("radio-housing", head, Point(0.52,0.36,0.56), "aluminium");
        model.rod(head-UP*0.28, head-UP*0.32, 0.026, 0x424548);
        obstacle("radio-feed", head-UP*0.30, Point(0.052,0.052,0.04), "aluminium");
        model.save("gantry.osgb");
    }

    void signal(Point base, float heading)
    {
        // Match the post and the housing (including the projecting lenses)
        // of SumoTrafficLightOsgVisualizer for this network's two approaches.
        obstacle("signal-post", base+UP*1.4, Point(0.11,0.11,2.8), "aluminium");
        obstacle("signal-head", base+UP*2.8-radial(heading*TAU/360)*0.0525, Point(0.355,0.36,0.86), "aluminium", heading);
    }

    // Articulated stone and brick elevations with recessed glazing and sills.
    void building(Point base, int floors, int masonry)
    {
        float h = floors*3.35;
        obstacle("building", base+UP*(h/2+0.09), Point(12.42,12.42,h+0.18), "brick");
        obstacle("roof", base+UP*(h+0.865), Point(4,3.2,1.37), "concrete");
        box(base+UP*(h/2), 12, 12, h, masonry);
        box(base+UP*0.4, 12.12, 12.12, 0.8, 0x918d84);
        box(base+UP*3.35, 12.38, 12.38, 0.25, 0xc6beae);
        box(base+UP*h, 12.42, 12.42, 0.28, 0xd1cabc);
        box(base+UP*(h+0.14), 11.7, 11.7, 0.08, 0x787976);
        box(base+UP*(h+0.85), 4, 3.2, 1.4, 0xa39e92);
        for (auto n : {X, -X, Y, -Y}) {
            auto t = UP ^ n;
            auto panel = [&](Point center, float width, float depth, float height, int color) {
                box(center, n.x() ? depth : width, n.x() ? width : depth, height, color);
            };
            for (int j = 0; j < floors; j++) {
                for (int k = -2; k <= 2; k++) {
                    bool entry = !j && !k;
                    auto p = base+n*6.015+t*(2.28*k)+UP*(3.35*j+(entry ? 0.14 : 0.91));
                    float height = entry ? 2.67 : 1.89;
                    float w = j ? 0.68 : 0.87;
                    float shade = 0.73+sample()*0.32;
                    panel(p+UP*(height/2), 2*w+0.15, 0.06, height+0.14, 0x383c3b);
                    auto glass = p+n*0.045;
                    surfaces.quad(glass-t*w, glass+t*w, glass+t*w+UP*height, glass-t*w+UP*height,
                        rgb(0x354347, shade), rgb(0x9caeb3, shade));
                    panel(glass+n*0.036+UP*(height/2), 0.052, 0.055, height, 0x393e3d);
                    panel(glass+n*0.038+UP*(height-0.45), 2*w, 0.055, 0.058, 0x393e3d);
                    if (!entry)
                        panel(p-UP*0.055, 2*w+0.33, 0.38, 0.135, 0xbfb8ab);
                }
            }
            // Project the building's shadow onto the pavement.
            auto cast = Point(-0.31, 0.24, 0)*h;
            if (n*cast > 0) {
                auto edge = base+n*6+UP*0.17;
                Color shadow(0.13, 0.16, 0.18, 0.23);
                soft.quad(edge-t*6, edge+t*6, edge+t*6+cast, edge-t*6+cast, shadow, shadow);
            }
            // Contact shade beneath the facade.
            auto foot = base+n*6+UP*0.16;
            Color dark(0.09, 0.10, 0.10, 0.32), clear(0, 0, 0, 0);
            soft.quad(foot-t*6, foot+t*6, foot+t*6+n*1.6, foot-t*6+n*1.6, dark, clear);
        }
    }

    void tree(Point p)
    {
        float height = plantTree(p);
        obstacle("trunk", p+UP*(height*0.33), Point(0.28,0.28,height*0.66), "wood");
        volume("crown", p+UP*height, "sphere 2.45", "forest");
    }

    void avenue(Point axis, int length, bool crossing)
    {
        auto side = UP ^ axis;
        float start = crossing ? 5.6 : 0;
        auto slab = [&](Point center, float along, float across, float h, int color) {
            box(center, axis.x() ? along : across, axis.x() ? across : along, h, color);
        };
        for (int s : {-1, 1}) {
            auto n = side*s;
            auto middle = axis*((length+start)/2);
            slab(middle+n*1.43+UP*0.012, length-start, 0.085, 0.015, 0xd2cfc0);
            slab(middle+n*1.69, length-start, 0.18, 0.31, 0xbcbab1);
            // Slab joints run across the pavement, with a granite service strip.
            for (float i = start; i < length; i += 1.5) {
                auto p = axis*(i+0.75);
                slab(p+n*2.26, 1.49, 0.94, 0.27, 0xb7b6af);
                for (int k = 0; k < 3; k++)
                    slab(p+n*(3.30+1.08*k), 1.491, 1.07, 0.27, sample() < 0.5 ? 0xcfcac0 : 0xd4cfc5);
            }
            Point extent = axis.x() ? Point(length-start,4.4,0.155) : Point(4.4,length-start,0.155);
            obstacle("sidewalk", middle+n*3.8+UP*0.0775, extent, "concrete");
        }
        if (crossing) {
            slab(axis*5.46+UP*0.01, 0.25, 2.85, 0.015, 0xdad7cc);
            for (int i = -2; i <= 2; i++)
                slab(axis*4.35+side*(i*0.58)+UP*0.01, 1.55, 0.32, 0.015, 0xd9d7ce);
        }
    }

    void build(bool crossing)
    {
        origin = crossing ? Point(150,100,0) : Point();
        environment.exceptions(std::ios::failbit | std::ios::badbit);
        environment.open(crossing ? "junction.xml" : "avenue.xml");
        environment << "<environment>\n";
        sky();
        gantry();
        std::swap(solid, surfaces);
        box(-UP*0.55, 560, 560, 1, 0x94a477);
        obstacle("ground", -UP*0.5, Point(560,560,1), "concrete");
        avenue(X, crossing ? 120 : 100, crossing);
        avenue(-X, crossing ? 120 : 100, crossing);
        if (crossing) {
            avenue(Y, 85, true);
            avenue(-Y, 75, true);
            for (int i : {-1, 1})
                for (int j : {-1, 1}) {
                    Point corner(i*4.45, j*4.45, 0);
                    box(corner, 2.29, 2.29, 0.26, 0xbcb8af);
                    obstacle("corner", corner+UP*0.065, Point(2.29,2.29,0.13), "concrete");
                }
            signal(Point(-12.6,-2.6,0), 0);
            signal(Point(-2.6,12.6,0), -90);
            building(Point(-31,13,0), 2, 0xf0ebdc);
            building(Point(15,-15,0), 3, 0xd5c4af);
            tree(Point(-37,24,0));
            tree(Point(11,10,0));
            tree(Point(-14,-9,0));
            tree(Point(24,-9,0));
        }
        else {
            building(Point(-15,-14,0), 2, 0xe8d8c0);
            building(Point(36,-14,0), 3, 0xf0ebdc);
            tree(Point(11,-8,0));
            tree(Point(-30,-9,0));
            tree(Point(22,12,0));
        }
        environment << "</environment>\n";
        environment.close();
        std::swap(solid, surfaces);
        // A translucent aggregate finish over the road, below paint and curbs.
        auto asphalt = rgb(0x686661);
        asphalt.a() = 0.55;
        patina.quad(Point(-280,-280,0.005), Point(280,-280,0.005), Point(280,280,0.005), Point(-280,280,0.005), asphalt, asphalt);
        if (crossing) {
            auto translated = new osg::MatrixTransform();
            translated->setMatrix(osg::Matrix::translate(origin));
            translated->addChild(root);
            root = translated;
        }
        save(crossing ? "junction.osgb" : "avenue.osgb");
    }
};

// The vehicle origin is on the road halfway between the bumpers. Dimensions
// are in metres. Bake diffuse shading for the unlit Qtenv scene.
struct Car : Model {
    bool estate;
    int paint;
    static constexpr float AXLE = 1.35;
    static constexpr float RADIUS = 0.329;
    static constexpr int TRIM = 0x202426;

    Car(bool estate, int paint) : estate(estate), paint(paint) {}

    static float blend(float a, float b, float t) { return a+(b-a)*t; }

    template<typename Surface, typename Finish>
    void panel(int columns, int rows, Surface point, Finish color)
    {
        for (int i = 0; i < columns; i++)
            for (int j = 0; j < rows; j++) {
                float u = float(i)/columns, v = float(j)/rows;
                float r = float(i+1)/columns, t = float(j+1)/rows;
                auto a = point(u,v), b = point(r,v), c = point(r,t), d = point(u,t);
                solid.triangle(a,b,c,color(u,v),color(r,v),color(r,t));
                solid.triangle(c,d,a,color(r,t),color(u,t),color(u,v));
            }
    }

    // Filleted tread shoulders, recessed brake disc and machined split spokes.
    void wheel(int s, float x)
    {
        Point center(x, s*0.785, RADIUS);
        auto rim = [&](float angle, float radius, float offset) {
            return center+Point(cos(angle)*radius, s*offset, sin(angle)*radius);
        };
        auto ring = [&](float r1, float y1, float r2, float y2, int tint) {
            panel(48, 1, [&](float u, float v) { return rim(TAU*u, blend(r1,r2,v), blend(y1,y2,v)); },
                [&](float u, float v) { return rgb(tint, 0.81+0.18*sin(u*TAU)+0.11*v); });
        };
        panel(24,1,[&](float u,float v) { return rim(TAU*u/2,0.38*v,-0.128); },
            [](float,float) { return rgb(0x121314); });
        ring(0.302, -0.107, RADIUS, -0.077, 0x252728);
        ring(RADIUS, -0.077, RADIUS, 0.077, 0x191b1d);
        ring(RADIUS, 0.077, 0.313, 0.102, 0x262829);
        ring(0.313, 0.102, 0.286, 0.112, 0x343536);
        ring(0.286, 0.112, 0.235, 0.106, 0x242627);
        ring(0.235, 0.106, 0.218, 0.109, 0xc3c6c6);
        ring(0.218, 0.109, 0.218, 0.052, 0x46494a);
        ring(0.218, 0.052, 0, 0.052, 0x181a1b);
        ring(0.172, 0.063, 0.063, 0.063, 0x727575);
        ring(0.181, 0.064, 0.172, 0.064, 0x484c4e);
        box(center+Point(-0.129,s*0.078,0.008),0.065,0.018,0.147,0x535658);
        for (int i = 0; i < 5; i++) {
            float angle = TAU*i/5;
            for (int k : {-1, 1}) {
                auto p = [&](float radius, float offset, float y) {
                    return rim(angle+k*offset, radius, y);
                };
                auto a = p(0.046, 0, 0.111), b = p(0.052, 0.42, 0.11);
                auto c = p(0.224, 0.29, 0.105), d = p(0.224, 0.175, 0.105);
                solid.quad(a,b,c,d,rgb(0x929697),rgb(0xd2d5d6));
                solid.quad(b,b-Y*(0.024*s),c-Y*(0.024*s),c,rgb(0x414446),rgb(0x66696b));
            }
            rod(rim(angle,0.038,0.11), rim(angle,0.038,0.118), 0.007, TRIM, 6);
        }
        rod(center, center+Y*(s*0.112), 0.056, 0x85898a, 24);
        rod(center+Y*(s*0.112), center+Y*(s*0.115), 0.027, TRIM, 24);
        shade(Point(x, center.y(), 0.029), X*0.48, Y*0.28, 0x070809, 0.82);
    }

    float belt(float x) const
    {
        float nose = std::max(0.f, x-1.12f);
        return 0.935-0.032*x-0.105*nose*nose;
    }

    // The lower edge follows the wheel openings. The shoulder flares over
    // both axles and tapers into the rounded bumper corners.
    float flank(float x, float z) const
    {
        float dx = std::abs(x)-AXLE;
        return 0.897+0.031*std::exp(-dx*dx*6)-0.07*std::pow((z-0.62)/0.52,2)
            -0.149*std::pow(std::abs(x)/2.10,15);
    }

    void side(int s)
    {
        auto at = [&](float x, float z, float extra = 0) { return Point(x,s*(flank(x,z)+extra),z); };
        auto arch = [](float x) {
            float dx = std::abs(std::abs(x)-AXLE);
            return dx < 0.374 ? RADIUS+std::sqrt(0.374f*0.374f-dx*dx) : 0.18f;
        };
        const float levels[] = {0.18,0.225,0.29,0.46,0.675,0.733,0.751,0.803};
        const float light[] = {0.32,0.55,0.73,0.64,0.89,0.80,1.02,0.91};
        for (int i = 0; i < 8; i++) {
            panel(224, 1, [&](float u, float v) {
                float x = blend(-2.10,2.10,u);
                float z = blend(levels[i], i == 7 ? belt(x) : levels[i+1], v);
                return at(x,std::max(std::min(z,belt(x)),arch(x)));
            }, [&](float u, float v) {
                return rgb(i == 0 ? TRIM : paint,blend(light[i],i == 7 ? 1.10f : light[i+1],v)*(0.94+0.06*cos(8*u)));
            });
        }
        for (float x : {-AXLE, AXLE}) {
            auto lip = [&](float angle, float radius, float inset) {
                return at(x+radius*cos(angle), RADIUS+radius*sin(angle), inset);
            };
            for (int i = 0; i < 36; i++) {
                float a = i*TAU/72, b = (i+1)*TAU/72;
                solid.quad(lip(a,0.369,-0.23),lip(b,0.369,-0.23),lip(b,0.369,0),lip(a,0.369,0),rgb(0x101112),rgb(TRIM));
                solid.quad(lip(a,0.369,0.005),lip(b,0.369,0.005),lip(b,0.392,0.006),lip(a,0.392,0.006),
                    rgb(paint,0.54),rgb(paint,1.03));
            }
            for (float dx : {-0.372f, 0.372f}) {
                auto p = at(x+dx,0.18), q = at(x+dx,RADIUS);
                solid.quad(p,q,q-Y*(s*0.23),p-Y*(s*0.23),rgb(TRIM),rgb(TRIM));
            }
            wheel(s,x);
        }
        // Door shuts follow the curvature of the sheet metal.
        for (float x : {-1.19f, -0.16f, 0.94f}) {
            auto seam = [&](float t) {
                float z = blend(x < -1 ? 0.595 : 0.246,belt(x),t);
                return at(x+(x < -1 ? 0.112 : 0.035)*(1-t),z,0.004);
            };
            for (int i = 0; i < 9; i++)
                rod(seam(i/9.f),seam((i+1)/9.f),0.004,0x353a3c,5);
        }
        auto sill = [&](float t) {
            float x = blend(-0.97,0.97,t);
            return at(x,0.258+0.026*std::pow(2*t-1,4),0.005);
        };
        for (int i = 0; i < 24; i++)
            rod(sill(i/24.f),sill((i+1)/24.f),0.006,0x585b5d,5);
        for (float x : {-1.01f,0.035f}) {
            float z = belt(x)-0.137;
            auto p = at(x,z,0.005);
            rod(p-X*0.091,p+X*0.091,0.022,0x333738);
            rod(p-X*0.085+Y*(s*0.021),p+X*0.085+Y*(s*0.021),0.016,0xaab0b2);
        }
        auto mirror = Point(0.81, s*0.993,1.02);
        rod(at(0.835,0.925),mirror,0.035,TRIM);
        panel(24, 10, [&](float u,float v) {
            float t = (v-0.5)*TAU/2;
            return mirror+Point(0.087*cos(TAU*u)*cos(t),0.125*sin(TAU*u)*cos(t),0.068*sin(t));
        }, [&](float, float v) { return rgb(v < 0.49 ? TRIM : paint,0.5+v*0.57); });
        panel(24,1,[&](float u,float v) {
            return mirror-X*0.087+Y*(0.092*v*cos(TAU*u))+UP*(0.049*v*sin(TAU*u));
        },[](float u,float v) { return rgb(0x9ca9ad,0.77+0.21*v*sin(TAU*u)); });
    }

    // Glasshouse cross sections. Each section runs from the side window
    // header to the roof centreline, including the curvature of the glass.
    void cabin(int s)
    {
        float rear = estate ? -1.99 : -1.69;
        float header = estate ? -1.62 : -0.89;
        float roof = estate ? 1.493 : 1.421;
        auto edge = [&](float x) { return Point(x,s*flank(x,belt(x)),belt(x)); };
        auto rail = [&](float x) {
            float t = (x-header)/(0.32-header);
            return Point(x,s*0.683,roof-0.032-0.072*std::pow(2*t-1,2)-0.02*std::pow(2*t-1,8));
        };
        auto glass = [&](float u, float v) {
            auto low = edge(blend(rear,1.12,u)), high = rail(blend(header,0.32,u));
            auto p = low*(1-v)+high*v;
            float curve = v*(1-v);
            p.y() += s*0.103*curve;
            p.z() += 0.166*curve;
            return p;
        };
        panel(68, 20, glass, [&](float u, float v) {
            float reflection = 0.13*std::tanh(27*(v-0.56+0.13*sin(8*u)));
            return rgb(0x697880,0.50+0.44*v+reflection+0.07*sin(11*u+v));
        });
        auto seal = [&](Point a, Point b, float radius, int color) { rod(a,b,radius,color,8); };
        for (int i = 0; i < 32; i++) {
            float a = i/32.f, b = (i+1)/32.f;
            seal(glass(a,0),glass(b,0),0.022,TRIM);
            seal(glass(a,0)+Y*(s*0.019),glass(b,0)+Y*(s*0.019),0.009,0xb7bdbe);
            seal(glass(a,1),glass(b,1),0.028,TRIM);
            seal(glass(a,1)+UP*0.015+Y*(s*0.014),glass(b,1)+UP*0.015+Y*(s*0.014),0.025,paint);
        }
        // Broad rear pillars and rounded upper corners.
        for (int end : {-1,1})
            panel(8,16,[&](float u, float v) {
                float width = (end == 1 ? 0.018 : 0.076)+0.044*std::pow(v,8)+0.022*std::pow(1-v,8);
                float t = end == 1 ? 1-u*width : u*width;
                return glass(t,v)+Y*(s*0.014);
            },[&](float u,float v) { return rgb(u > 0.85 ? TRIM : paint,0.68+0.31*v); });

        // Quarter windows and B pillars.
        for (float x : {-1.18f,-0.16f}) {

            panel(1,10,[&](float u,float v) {
                float left = blend(rear,header,v), right = blend(1.12,0.32,v);
                float target = x < header ? header+0.1 : x-0.076;
                float pos = blend(x,target,v)+(u-0.5)*(x < -1 ? 0.047 : 0.114);
                return glass((pos-left)/(right-left),v)+Y*(s*0.008);
            }, [](float,float v) { return rgb(TRIM,0.7+0.6*v); });
        }
        for (int end : {-1,1}) {
            auto screen = [&](float u, float v) {
                auto p = glass(end == 1 ? 1 : 0,v);
                p.x() += end*0.065*sin(v*TAU/2)*(1-u*u);
                p.z() += (0.046+0.017*sin(v*TAU/2))*(1-u*u);
                p.y() *= u;
                return p;
            };
            panel(28,24,screen,[&](float u,float v) {
                return rgb(0x81949e,0.40+0.56*v-0.12*u*u+0.10*std::tanh(19*(v-0.51-0.23*u*u)));
            });
            for (int i = 0; i < 12; i++) {
                float t = i/12.f, next = (i+1)/12.f;
                seal(screen(1,t),screen(1,next),end == 1 ? 0.037 : 0.055,paint);
                seal(screen(0.94,t),screen(0.94,next),0.012,TRIM);
                seal(screen(t,1),screen(next,1),0.014,TRIM);
                seal(screen(t,0),screen(next,0),0.013,TRIM);
            }
            if (end == 1) {
                for (int j = 0; j < 8; j++)
                    seal(screen(j*0.113,0.05)+X*0.008,screen((j+1)*0.113,0.05)+X*0.008,0.009,TRIM);
            }
            if (end < 0) {
                for (int i = 1; i < 10; i++)
                    for (int j = 0; j < 8; j++)
                        seal(screen(j*0.118,i*0.09)-X*0.003,screen((j+1)*0.118,i*0.09)-X*0.003,0.0016,0x39464d);
                seal(screen(0,0.94)-X*0.006,screen(0.25,0.94)-X*0.006,0.014,0x98211e);
            }
            panel(20,1,[&](float u,float v) {
                float x = blend(end == 1 ? 1.12 : rear, end*2.10,u);
                auto deck = screen(1,0)*(1-u)+face(end,s,1)*u;
                return deck*(1-v)+edge(x)*v;
            }, [&](float,float v) { return rgb(paint,1.08-0.09*v); });
            // Hood and rear deck meet the bumper at its upper contour.
            panel(16,12,[&](float u,float v) {
                auto start = screen(u,0);
                auto finish = face(end,s*u,1);
                auto p = start*(1-v)+finish*v;
                p.z() += 0.043*sin(v*TAU/2)*(1-u*u);
                return p;
            }, [&](float u,float v) { return rgb(paint,1.02+0.08*u-0.18*v*v-0.12*std::exp(-800*(u-0.78)*(u-0.78))); });
        }
        auto top = [&](float u,float v) {
            auto p = rail(blend(header,0.32,v));
            p.z() += 0.046*(1-u*u);
            p.y() *= u;
            return p;
        };
        panel(16,24,top,[&](float u,float v) { return rgb(paint,0.94+0.13*sin(v*TAU/2)+0.055*u); });
        if (estate)
            for (int i = 0; i < 16; i++)
                seal(top(0.87,0.06+i*0.054)+UP*0.024,top(0.87,0.06+(i+1)*0.054)+UP*0.024,0.022,0x505659);
    }

    Point face(int end, float u, float v) const
    {
        float z = blend(0.18,belt(end*2.10),v);
        float crown = 1-u*u;
        float reach = 0.15-0.082*std::pow((v-0.36)/0.67,2);
        return Point(end*(2.10+reach*(1-u*u*u*u*u*u)), u*flank(end*2.10,z), z+0.043*crown*v);
    }

    void bumper(int end)
    {
        bool front = end == 1;
        panel(48,24,[&](float u,float v) { return face(end,2*u-1,v); },
            [&](float u,float v) {
                return rgb(v < 0.115 ? TRIM : paint,0.54+0.34*v+0.12*sin(v*13)+0.08*cos(2*u*TAU));
            });
        // Inset grille, lamp housings and plate follow the bumper curvature.
        auto band = [&](float left,float right,float bottom,float top,float slope,float offset,int tint) {
            panel(24,2,[&](float u,float v) {
                float y = blend(left,right,u);
                return face(end,y,blend(bottom,top,v)+slope*std::abs(y))+X*(end*offset);
            }, [&](float u,float v) { return rgb(tint,0.7+0.34*v+0.09*sin(17*u)); });
        };
        if (front) {
            band(-0.74,0.74,0.13,0.39,0,0.003,0x15191b);
            for (int i = 0; i < 3; i++)
                band(-0.73,0.73,0.182+i*0.066,0.195+i*0.066,0,0.005,0x42484a);
            band(-0.54,0.54,0.46,0.76,0,0.003,TRIM);
            for (int i = 0; i < 5; i++)
                band(-0.53,0.53,0.49+i*0.058,0.505+i*0.058,0,0.006,0x5e6364);
            band(-0.54,0.54,0.746,0.77,0,0.006,0xb6b8b8);
        }
        else {
            band(-0.92,0.92,0.48,0.493,0.018,0.004,0x45494b);
            band(-0.39,0.39,0.31,0.48,0,0.006,0x3c4347);
            band(-0.93,0.93,0.928,0.952,0,0.003,0x333a3e);
        }
        for (int s : {-1,1}) {
            float slope = front ? 0.197 : 0.105;
            band(s*0.45,s*1.0,0.52,0.735,slope,0.006,front ? 0x303638 : 0x62171a);
            band(s*0.48,s*1.0,0.55,0.708,slope,0.009,front ? 0x9ea8ad : 0xae2120);
            band(s*0.51,s*0.94,0.62,0.66,slope,0.012,front ? 0xf2f2eb : 0xe94236);
            band(s*0.62,s*0.89,0.554,0.588,slope,0.012,front ? 0x4c585c : 0xe0d5cc);
            band(s*0.765,s*0.936,0.16,front ? 0.36 : 0.207,0,0.008,front ? TRIM : 0x9f2522);
            // The outer lens wraps into the fender.
            panel(12,3,[&](float u,float v) {
                float x = end*(2.10-0.245*u);
                float z = face(end,s,0.55+0.158*v+slope).z()+u*(0.082-0.074*v);
                return Point(x+end*0.009*(1-u),s*(flank(x,z)+0.005),z);
            },[&](float,float v) { return rgb(front ? 0x9ca8ac : 0x9b2220,0.53+0.49*v); });
            if (!front) {
                auto p = face(end,s*0.76,0.102);
                rod(p,p-X*0.036,0.047,0x92979a,20);
                rod(p-X*0.036,p-X*0.038,0.038,0x141619,20);
            }
            if (front) {
                for (float y : {0.64f,0.81f}) {
                    auto p = face(end,s*y,0.6+slope*y);
                    rod(p,p+X*0.016,0.048,0x303536,16);
                    rod(p+X*0.016,p+X*0.018,0.033,0xbac8cd,16);
                }
            }
        }
        auto badge = face(end,0,front ? 0.62 : 0.68);
        rod(badge,badge+X*(end*0.018),0.054,0xbec5c8,24);
        rod(badge+X*(end*0.018),badge+X*(end*0.020),0.043,0x263236,24);
        float h = front ? 0.417 : 0.50;
        float x = face(end,0,(h-0.18)/(belt(end*2.10)-0.137)).x();
        box(Point(x+end*0.011,0,h),0.018,0.535,0.124,TRIM);
        box(Point(x+end*0.022,0,h),0.006,0.516,0.108,0xf3f2e9);
        box(Point(x+end*0.027,-end*0.234,h),0.005,0.041,0.103,0x2d5081);
        // Fictional INET 01 / INET 02 registration plates.
        const int glyphs[][7] = {
            {31,4,4,4,4,4,31}, {17,25,25,21,19,19,17}, {31,16,16,30,16,16,31},
            {31,4,4,4,4,4,4}, {14,17,17,17,17,17,14}, {4,12,4,4,4,4,14}, {14,17,1,2,4,8,31}
        };
        auto ink = rgb(TRIM);
        for (int i = 0; i < 6; i++)
            for (int j = 0; j < 7; j++)
                for (int k = 0; k < 5; k++)
                    if (glyphs[i == 5 && !estate ? 6 : i][j] & (16 >> k)) {
                        Point p(x+end*0.027,end*(0.064*i-0.156+(k-2)*0.010+(i>=4 ? 0.018 : 0)),h+(3-j)*0.011);
                        auto a = Y*0.0051, b = UP*0.0056;
                        solid.quad(p-a-b,p+a-b,p+a+b,p-a+b,ink,ink);
                    }
    }

    void build(const char *file)
    {
        for (int s : {-1,1}) {
            side(s);
            cabin(s);
            bumper(s);
        }
        box(UP*0.225,4.14,1.45,0.086,TRIM);
        // Include plates and trim in the 4.5 m envelope without moving the axles.
        for (int end : {-1,1}) {
            float reach = 0;
            for (const auto& p : *solid.positions)
                reach = std::max(reach, end*p.x());
            for (auto& p : *solid.positions)
                if (end*p.x() > 2.10)
                    p.x() = end*(2.10+0.15*(end*p.x()-2.10)/(reach-2.10));
        }
        auto bounds = osg::BoundingBox();
        for (const auto& p : *solid.positions)
            bounds.expandBy(p);
        if (std::abs(bounds.xMax()-2.25) > 1e-5 || std::abs(bounds.xMin()+2.25) > 1e-5 || std::abs(bounds.zMin()) > 1e-5)
            throw std::runtime_error("Vehicle bumper or tyre alignment error");
        shade(UP*0.024,X*3.18,Y*1.52,0x111314,0.94);
        shade(Point(-0.25,0.21,0.021),X*2.95,Y*1.49,0x171b1e,0.61);
        save(file);
    }
};

int main()
{
    District().build(true);
    District().build(false);
    Car(true, 0xe1e2df).build("pearl.osgb");
    Car(false, 0x637787).build("slate.osgb");

}

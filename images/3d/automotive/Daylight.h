// SPDX-License-Identifier: LGPL-3.0-or-later
// Offline source for the ITS-G5 daylight models. All distances are in metres.
#pragma once

#include <algorithm>
#include <array>
#include <osg/Texture2D>
#include <osg/MatrixTransform>
#include <cmath>
#include <fstream>
#include <sstream>
#include <random>
#include <stdexcept>
#include <osg/BlendFunc>
#include <osg/Depth>
#include <osg/Geode>
#include <osg/Geometry>
#include <osgDB/WriteFile>

using Point = osg::Vec3;
using Color = osg::Vec4;
constexpr double TAU = 6.283185307179586;
const Point UP(0, 0, 1);
const Point X(1, 0, 0);
const Point Y(0, 1, 0);

static Color rgb(int hex, float brightness = 1)
{
    return Color((hex >> 16) * brightness / 255, ((hex >> 8) & 255) * brightness / 255, (hex & 255) * brightness / 255, 1);
}

static Point radial(double angle)
{
    return Point(cos(angle), sin(angle), 0);
}

// Batch opaque faces and soft light/shadow gradients separately.
struct Mesh {
    osg::ref_ptr<osg::Vec3Array> positions = new osg::Vec3Array();
    osg::ref_ptr<osg::Vec4Array> colors = new osg::Vec4Array();

    void triangle(Point a, Point b, Point c, Color ca, Color cb, Color cc)
    {
        for (auto p : {a, b, c})
            positions->push_back(p);
        for (auto color : {ca, cb, cc})
            colors->push_back(color);
    }

    void quad(Point a, Point b, Point c, Point d, Color low, Color high)
    {
        triangle(a, b, c, low, low, high);
        triangle(c, d, a, high, high, low);
    }

    // Repeat a fine grain with several scales of weathering. World-space
    // coordinates keep adjacent paving slabs and facade panels continuous.
    void weather(osg::Geometry& geometry, bool translucent)
    {
        constexpr int size = 512;
        std::mt19937 noise{27};
        std::vector<float> grain(size*size, 0);
        for (int step : {1, 3, 12, 48, 96}) {
            int pitch = size/step;
            std::vector<float> grid(pitch*pitch);
            for (auto& sample : grid)
                sample = int(noise()%101)-50;
            for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++) {
                    double u = double(x)*pitch/size, v = double(y)*pitch/size;
                    int i = u, j = v;
                    auto row = [&](int k) {
                        auto p = &grid[(k%pitch)*pitch];
                        return p[i]*(1-u+i)+p[(i+1)%pitch]*(u-i);
                    };
                    grain[y*size+x] += (row(j)*(1-v+j)+row(j+1)*(v-j)) / std::pow(step, 0.35);
                }
        }
        auto image = new osg::Image();
        image->allocateImage(size, size, 1, GL_LUMINANCE, GL_UNSIGNED_BYTE);
        for (int i = 0; i < size*size; i++)
            image->data()[i] = std::clamp(214.f+grain[i]*(translucent ? 1.f : 0.38f), 0.f, 255.f);
        auto texture = new osg::Texture2D(image);
        texture->setWrap(osg::Texture::WRAP_S, osg::Texture::REPEAT);
        texture->setWrap(osg::Texture::WRAP_T, osg::Texture::REPEAT);
        texture->setFilter(osg::Texture::MIN_FILTER, osg::Texture::LINEAR_MIPMAP_LINEAR);
        geometry.getOrCreateStateSet()->setTextureAttributeAndModes(0, texture);
        auto uv = new osg::Vec2Array();
        for (auto p : *positions)
            uv->push_back(osg::Vec2(p.x()+p.z(), p.y()+p.z())/9);
        geometry.setTexCoordArray(0, uv);
    }

    void attach(osg::Geode& node, bool translucent, bool textured = false)
    {
        if (positions->empty())
            return;
        auto geometry = new osg::Geometry();
        geometry->setVertexArray(positions);
        geometry->setColorArray(colors, osg::Array::BIND_PER_VERTEX);
        geometry->addPrimitiveSet(new osg::DrawArrays(GL_TRIANGLES, 0, positions->size()));
        if (textured)
            weather(*geometry, translucent);
        if (translucent) {
            auto state = geometry->getOrCreateStateSet();
            state->setAttributeAndModes(new osg::BlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA));
            state->setAttributeAndModes(new osg::Depth(osg::Depth::LEQUAL, 0, 1, false));
            state->setRenderingHint(osg::StateSet::TRANSPARENT_BIN);
        }
        node.addDrawable(geometry);
    }
};

struct Model {
    Mesh solid, soft;

    osg::ref_ptr<osg::Group> root = new osg::Group();
    Mesh surfaces, patina;

    void save(const char *file)
    {
        osg::ref_ptr<osg::Geode> node = new osg::Geode();
        node->getOrCreateStateSet()->setMode(GL_LIGHTING, osg::StateAttribute::OFF);
        root->addChild(node);
        solid.attach(*node, false);
        surfaces.attach(*node, false, true);
        patina.attach(*node, true, true);
        soft.attach(*node, true);
        if (!osgDB::writeNodeFile(*root, file, new osgDB::Options("Compressor=zlib")))
            throw std::runtime_error(file);
    }

    void shade(Point center, Point u, Point v, int tint, float opacity)
    {
        Color core = rgb(tint), edge = core;
        core.a() = opacity;
        edge.a() = 0;
        auto rim = [&](double t) { return center + u * cos(t) + v * sin(t); };
        for (int i = 0; i < 24; i++)
            soft.triangle(center, rim(i * TAU / 24), rim((i + 1) * TAU / 24), core, edge, edge);
    }

    void box(Point center, float width, float depth, float height, int tint)
    {
        auto x = X * (width / 2), y = Y * (depth / 2), z = UP * (height / 2);
        auto face = [&](Point p, Point u, Point v, float light) {
            solid.quad(p-u-v, p+u-v, p+u+v, p-u+v, rgb(tint, light * (v.z() ? 0.90 : 1)), rgb(tint, light));
        };
        face(center+x, y, z, 0.82);
        face(center-x, -y, z, 0.68);
        face(center+y, -x, z, 0.94);
        face(center-y, x, z, 0.74);
        face(center+z, x, y, 1.12);
        face(center-z, x, -y, 0.56);
    }

    void rod(Point a, Point b, float radius, int tint, int count = 8)
    {
        auto axis = b-a;
        auto u = axis ^ (std::abs(axis.x()) < std::abs(axis.z()) ? X : UP);
        u.normalize();
        auto v = axis ^ u;
        v.normalize();
        auto rim = [&](double t) { return (u * cos(t) + v * sin(t)) * radius; };
        for (int i = 0; i < count; i++) {
            auto p = rim(i * TAU / count), q = rim((i+1) * TAU / count);
            auto color = rgb(tint, 0.85 + 0.15 * sin(i * TAU / count));
            solid.quad(a+p, a+q, b+q, b+p, color, color);
            solid.triangle(b, b+p, b+q, color, color, color);
            solid.triangle(a, a+q, a+p, color, color, color);
        }
    }
};

struct DaylightScene : Model {
    std::mt19937 random{55};
    float sample() { return random() / 4294967296.0; }

    void sky()
    {
        for (int i = 0; i < 80; i++) {
            auto a = radial(i*TAU/80)*400, b = radial((i+1)*TAU/80)*400;
            solid.quad(a-UP*30, b-UP*30, b+UP*160, a+UP*160, rgb(0xf6f6ed), rgb(0x9dbbd1));
            solid.triangle(a+UP*160, b+UP*160, UP*480, rgb(0x9dbbd1), rgb(0x9dbbd1), rgb(0x789db6));
        }
    }

    std::array<osg::ref_ptr<osg::Geode>, 4> trees;

    void growTree(Point p, float height)
    {
        rod(p, p+UP*(height*0.66), 0.14, 0x645749);
        // Uneven clusters of leaf sprays around the branch tips.
        for (int i = 0; i < 13; i++) {
            auto offset = radial(i*2.4)*(0.55+sample()*0.98);
            auto tip = p+offset+UP*(height-0.92+1.9*sample());
            rod(p+UP*(height*0.41), tip, 0.048, 0x615446, 5);
            for (int j = 0; j < 440; j++) {
                auto d = radial(sample()*TAU);
                float z = 2*sample()-1;
                auto q = tip+d*(1.12*sqrt(1-z*z))+UP*(z*1.27);
                float light = 0.77+0.23*z+0.13*d.y()-0.12*d.x()+0.26*sample();
                auto u = radial(sample()*TAU)*(0.08+0.14*sample());
                auto v = UP*(0.09+sample()*0.15)+d*0.17;
                solid.triangle(q-u, q+u, q+v, rgb(0x465b34, light), rgb(0x647942, light), rgb(0x91a36a, light));
            }
        }
    }

    float plantTree(Point p)
    {
        int kind = random()%trees.size();
        float height = 4.6+kind*0.55;
        if (!trees[kind]) {
            trees[kind] = new osg::Geode();
            trees[kind]->getOrCreateStateSet()->setMode(GL_LIGHTING, osg::StateAttribute::OFF);
            Mesh crown;
            std::swap(solid, crown);
            growTree(Point(), height);
            std::swap(solid, crown);
            crown.attach(*trees[kind], false);
        }
        auto instance = new osg::MatrixTransform();
        instance->setMatrix(osg::Matrix::rotate(sample()*TAU, UP)*osg::Matrix::translate(p));
        instance->addChild(trees[kind]);
        root->addChild(instance);
        auto foot = p+UP*0.164;
        auto trunk = foot+Point(-0.31, 0.24, 0)*(height*0.6);
        Color dark(0.095, 0.12, 0.125, 0.32);
        soft.quad(foot-X*0.15, foot+X*0.15, trunk+X*0.08, trunk-X*0.08, dark, dark);
        shade(p+UP*0.158, X*1.45, Y*1.45, 0x222019, 0.58);
        auto shadow = p+Point(-0.31, 0.24, 0)*height+UP*0.168;
        shade(shadow, X*3.5, Y*3.3, 0x202720, 0.29);
        for (int i = 0; i < 35; i++)
            shade(shadow+radial(sample()*TAU)*(2.2*sample()), X*0.8, Y*0.8, 0x1f2925, 0.10);
        return height;
    }
};

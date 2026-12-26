// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once
#include "inet/applications/base/ApplicationBase.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/transportlayer/contract/tcp/TcpSocket.h"
#include "rodas/applications/automotive/Wire.h"

namespace inet::automotive {

// One stream per simulated endpoint. Each protocol validates its own
// eight-byte prefix before StreamReader collects the rest of the body.
class TcpEndpoint : public ApplicationBase, public TcpSocket::ICallback
{
  protected:
    TcpSocket tcp;
    wire::StreamReader reader;
    bool connected = false;

    void openTcp(int port, L3Address peer = L3Address())
    {
        reader.reset();
        if (tcp.getState() != TcpSocket::NOT_BOUND)
            tcp.renewSocket();
        tcp.setOutputGate(gate("socketOut"));
        tcp.setCallback(this);
        if (peer.isUnspecified()) {
            tcp.bind(port);
            tcp.listenOnce();
        }
        else
            tcp.connect(peer, port);
    }

    void transmit(const wire::Bytes& data)
    {
        if (connected)
            tcp.send(new Packet("stream", makeShared<BytesChunk>(data)));
    }

    virtual void streamOpened() {}
    virtual void streamClosed() {}
    virtual void validateHeader(const wire::Bytes& header) = 0;
    virtual void receiveFrame(const wire::Bytes& frame) = 0;

    void socketAvailable(TcpSocket *s, TcpAvailableInfo *info) override { s->accept(info->getNewSocketId()); }
    void socketEstablished(TcpSocket *) override { connected = true; streamOpened(); }
    void socketPeerClosed(TcpSocket *s) override { connected = false; s->close(); }
    void socketClosed(TcpSocket *) override { connected = false; reader.reset(); streamClosed(); }
    void socketFailure(TcpSocket *s, int) override { socketClosed(s); }
    void socketStatusArrived(TcpSocket *, TcpStatusInfo *info) override { delete info; }
    void socketDeleted(TcpSocket *) override {}
    void socketDataArrived(TcpSocket *, Packet *packet, bool) override
    {
        std::unique_ptr<Packet> owned(packet);
        try {
            reader.feed(packet->peekDataAsBytes()->getBytes(),
                [this](const auto& h) { validateHeader(h); },
                [this](const auto& data) { receiveFrame(data); });
        }
        catch (const std::invalid_argument& error) {
            EV_WARN << "Closing stream after invalid header " << error.what() << endl;
            reader.reset();
            tcp.close();
        }
    }
};

} // namespace inet::automotive

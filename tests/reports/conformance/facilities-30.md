# Revocation delivered to two roadwork receivers

The [independent message generator](../../../examples/automotive/ivim/check_distribution30.py) uses Pycrate to encode an IVIM roadwork message and signs it with a synthetic credential. Two receivers initially request 5 m/s. Before a second message requests 10 m/s, each receives two notices over the simulated link. Each notice contains the local RVR1 marker, a 32-byte subject key and the authority's Ed25519 signature. Trust starts from a configured public key.

| Notices | Signer of update | Outcome at both receivers |
| --- | --- | --- |
| Unauthorized signature twice | Original | Ignore both notices and accept update |
| Valid revocation and duplicate | Original | Record one addition, recognize duplicate and reject update |
| Original key then another key | Original | Record both additions and reject update |
| Valid revocation and duplicate | Replacement | Accept update |

The third run distinguishes an accumulating set from a single entry overwritten on each notice. It does not subsequently probe the second subject. The checker requires notice and decision events within 50 ms windows starting at the corresponding sends. It checks the sequence of requested limits through removal, leaving their exact timing and actual vehicle motion outside the claim.

The generator runs separately from the receiver code and supplies fixed inputs. Live interoperability with a second station, standardized credential distribution, revocation expiry and recovery after restart remain open. Run `python3 examples/automotive/ivim/check_distribution30.py` with the release environment, Pycrate and PyCryptodomex available.

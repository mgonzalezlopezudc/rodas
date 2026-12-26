Saved ITS-G5 feature selections
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

If you use standalone RODAS, select the INET checkout with ``INET_ROOT`` and
rebuild the separate RODAS library. The ``setenv`` and ``make`` commands leave
saved project features alone. The migration steps here apply to projects saved
with the original INET automotive branch.

In an older integrated project, the IDE may enable a new ITS-G5 feature
even though the saved profile disables one of its dependencies, such as
Wi-Fi or mobility. Open **Project Features** and check the dependencies
of the ITS-G5 station before enabling the showcases.

The integrated branch's migration helper reads ``.oppfeatures`` and
``.oppfeaturestate``. It disables stations and showcases whose prerequisites
are missing. For projects that already use ``SumoOsgShowcases``, it
enables ``SumoOsgVisualization``, which supplies the shared 3D renderers.
Refresh the project and reopen **Project Features** to see those changes.

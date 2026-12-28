.. container::
   :name: id1

   .. raw:: html

      <figure class="route-map priority-exchange" aria-label="Two requests and one status broadcast">
        <p>Two requests and one status broadcast<small>Intersection 42 · Requests, run 0 · simulation time in milliseconds</small></p>
        <div class="path-label">Station 501 · eastbound ambulance</div>
        <ol aria-label="Eastbound request">
          <li class="device vehicle"><strong>401.000 ms</strong>501 submits request 7</li>
          <li class="device roadside"><strong>405.224 ms</strong>Processing for 501</li>
          <li class="elapsed"><strong>4.224 ms</strong>Time to first reply</li>
        </ol>
        <div class="path-label">Station 502 · side road ambulance</div>
        <ol aria-label="Side road request">
          <li class="device vehicle"><strong>402.000 ms</strong>502 submits request 7</li>
          <li class="device roadside"><strong>405.224 ms</strong>Rejected for 502</li>
          <li class="elapsed"><strong>3.224 ms</strong>Time to first reply</li>
        </ol>
        <p>Both replies travel in the same broadcast. Station 502 waits one millisecond less because it sent its request one millisecond later.</p>
      </figure>

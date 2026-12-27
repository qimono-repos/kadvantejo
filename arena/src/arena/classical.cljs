(ns arena.classical
  "The classical opponent: exact energies in pure Clojure, timed, against the references.
  Run from arena/: npx nbb -cp src -m arena.classical"
  (:require ["fs" :as fs] ["path" :as path] [arena.exact :as exact] [arena.main :as m]))

(defn -main [& _]
  (println "| Instance | Exact energy (Ha) | Off the PySCF reference | States | Lanczos steps | Seconds |")
  (println "|---|---|---|---|---|---|")
  (doseq [{:keys [name energy]} (m/read-json "rounds/round-1/public_references.json")]
    (let [inst (m/read-json (path/join "rounds/round-1/instances" (str name ".json")))
          t0   (js/performance.now)
          r    (exact/ground-state-energy inst)
          secs (/ (- (js/performance.now) t0) 1000)]
      (println (str "| " name " | " (.toFixed (:energy r) 8) " | " (.toExponential (- (:energy r) energy) 1)
                    " | " (:states r) " | " (:iterations r) " | " (.toFixed secs 1) " |")))))

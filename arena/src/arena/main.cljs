(ns arena.main
  "Command line for the referee. Run from arena/: npx nbb -cp src -m arena.main [task]"
  (:require ["fs" :as fs] ["path" :as path] [clojure.string :as str] [arena.grade :as g]))

(def hartree->kcal 627.509474)

(defn read-json [f] (js->clj (js/JSON.parse (fs/readFileSync f "utf8")) :keywordize-keys true))

(defn- fixed [x n] (.toFixed x n))

(defn- signed [x n]
  (let [s (fixed x n)]
    (cond (zero? (js/parseFloat s)) (fixed 0 n)
          (neg? x) s
          :else (str "+" s))))

(defn- row [i {:keys [entry verdict delta error_bar cost kind team problems]}]
  (if (= verdict :invalid)
    (str "| " (inc i) " | " entry " | invalid | " (str/join "; " problems) " | | | |")
    (str "| " (inc i) " | " entry " | **" (name verdict) "** | " (signed (* hartree->kcal delta) 3)
         " | " (fixed (* hartree->kcal error_bar) 3) " | " (fixed (:core_seconds cost) 3)
         " | " kind ", " (:model team) " |")))

(defn load-task [id]
  (let [dir (path/join "tasks" id) entries (path/join "entries" id)]
    {:task      (read-json (path/join dir "task.json"))
     :reference (read-json (path/join dir "reference.json"))
     :entries   (->> (fs/readdirSync entries) (filter #(str/ends-with? % ".json")) sort
                     (mapv #(read-json (path/join entries %))))}))

(defn board [id]
  (let [{:keys [task reference entries]} (load-task id)]
    (str/join "\n"
              (concat [(str "# " (:title task) " (`" id "`)") ""
                       (str "Status: " (:status task) ".") ""
                       (str "Reference " (:energy reference) " Ha, " (:method reference)
                            ". Tolerance " (fixed (* hartree->kcal (:tolerance task)) 2) " kcal/mol.") ""
                       "| # | Entry | Verdict | Miss (kcal/mol) | Error bar | Core-seconds | Kind, model |"
                       "|---|---|---|---|---|---|---|"]
                      (map-indexed row (g/leaderboard task reference entries))
                      [""]))))

(defn -main [& [id]]
  (println (board (or id "t0-h4-chain"))))

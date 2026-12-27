(ns arena.round
  "Board of a round. Run from arena/: npx nbb -cp src -m arena.round [public|sealed]"
  (:require ["fs" :as fs] ["path" :as path] [clojure.string :as str]
            [arena.contest :as c] [arena.main :as m]))

(def dir "rounds/round-1")
(def tolerance 0.0015936)

(defn- kcal [x n] (if x (.toFixed (* m/hartree->kcal x) n) "-"))

(defn- cell [{:keys [verdict miss error]}]
  (if error (str "failed: " error) (str (name verdict) (when miss (str " (" (kcal miss 2) ")")))))

(defn board [stage]
  (let [file  (str "result-" stage ".json")
        teams (->> (fs/readdirSync (path/join dir "teams")) sort
                   (map #(path/join dir "teams" % file)) (filter #(fs/existsSync %)) (map m/read-json))
        names (map :instance (:results (first teams)))]
    (str/join "\n"
              (concat [(str "# Round 1, " stage " instances") ""
                       "Stretched N2, 12 qubits, tolerance 1 kcal/mol. In brackets: the miss in kcal/mol, measured by the judge." ""
                       (str "| # | Team | Solved | Within 1 kcal/mol | CX gates | " (str/join " | " names) " |")
                       (str "|---|---|---|---|---|" (apply str (repeat (count names) "---|")))]
                      (map-indexed (fn [i {:keys [team house solved accurate cx results]}]
                                     (str "| " (if house "house" (inc i)) " | " team " | " solved "/" (count results)
                                          " | " accurate "/" (count results) " | " (or cx "-") " | "
                                          (str/join " | " (map cell results)) " |"))
                                   (c/ranking tolerance 6 teams))
                      [""]))))

(defn -main [& [stage]] (println (board (or stage "public"))))

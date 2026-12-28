(ns sprint-test
  (:require [clojure.test :refer [deftest is run-tests]] [arena.sprint :as s]))

(defn a [sha stage & rows]
  {:stage stage :entry_sha256 sha :attempt "attempt-1" :moves 1
   :results (mapv (fn [[miss cx]] {:miss_kcal miss :cx cx :solved (<= miss 1.0)}) rows)})

(deftest ranks
  (is (= ["short" "long" "half" "near" "empty"]
         (map :team (s/ranking [{:team "empty" :attempts [(a 1 "public" [79 0] [175 0])]}
                                {:team "near"  :attempts [(a 2 "public" [1.1 90] [1.2 90])]}
                                {:team "half"  :attempts [(a 3 "public" [0.9 10] [1.2 10])]}
                                {:team "long"  :attempts [(a 4 "public" [0.1 300] [0.1 300])]}
                                {:team "short" :attempts [(a 5 "public" [0.9 200] [0.9 210])]}])))))

(deftest best-attempt
  (is (= 2 (:entry_sha256 (s/best [(a 1 "public" [5 1] [5 1]) (a 2 "public" [2 9] [3 9])]))))
  ;; the sealed run counts only for the attempt that was best in public
  (is (= [2 3] ((juxt :solved :total)
                (s/best [(a 1 "public" [0.5 9] [0.5 9]) (a 1 "sealed" [4 9]) (a 2 "sealed" [0 0])])))))

(let [{:keys [fail error]} (run-tests 'sprint-test)]
  (when (pos? (+ fail error)) (js/process.exit 1)))
